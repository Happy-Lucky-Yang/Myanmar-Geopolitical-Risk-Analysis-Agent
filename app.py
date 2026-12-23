"""
缅甸地缘风险智能分析原型系统 - Flask 主入口

页面路由：
  GET  /         - 对话分析页面
  GET  /map      - 风险地图页面
  GET  /trend    - 趋势预测页面

API 接口：
  POST /api/analyze    - 接收文本，返回完整分析结果
  GET  /api/gdelt      - 查询 GDELT 事件数据
  GET  /api/scheduler  - 查看调度器状态
  POST /api/scheduler  - 手动触发爬取/分析任务
  GET  /api/map        - 返回省级风险分级填色地图 HTML
  GET  /api/trend      - 返回趋势数据 JSON
  GET  /health         - 健康检查
"""
import sys
import os
import re
import logging
import threading
from urllib.parse import urlencode

# 确保项目根目录在 sys.path 中，以便各模块相互导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify, Response, render_template, redirect, g
from flask.json.provider import DefaultJSONProvider
from utils.data_contract import RISK_VERSION, business_date, calendar_series, coverage_metadata, json_safe, time_window, utc_now
try:
    from flask_cors import CORS
except ImportError:
    def CORS(flask_app, *args, **kwargs):
        logging.getLogger(__name__).warning("flask-cors 未安装，跨域支持已禁用")
        return flask_app
from datetime import datetime

# 导入各模块
from utils.config import load_config, get_flask_config
from analyzer.ner import get_ner_extractor
from analyzer.sentiment import get_sentiment_analyzer
from analyzer.llm_client import build_degraded_result, get_llm_client
from analyzer.risk_scorer import get_risk_scorer
from analyzer.trend import get_trend_analyzer
from analyzer.prompts import NEWS_ANALYSIS_PROMPT, build_analysis_prompt
from analyzer.data_loader import get_data_loader
from analyzer.knowledge_graph import get_knowledge_graph
from analyzer.report_generator import get_report_generator, SnapshotChanged
from visualization.chart_gen import get_chart_generator
from data.scheduler import get_scheduler

# ============================================================
# Flask 应用初始化
# ============================================================
app = Flask(__name__)
class FiniteJSONProvider(DefaultJSONProvider):
    def dumps(self, obj, **kwargs):
        kwargs['allow_nan'] = False
        return super().dumps(json_safe(obj), **kwargs)
app.json = FiniteJSONProvider(app)
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024
_flask_runtime_cfg = get_flask_config()
CORS(
    app,
    resources={r"/api/*": {"origins": _flask_runtime_cfg.get(
        "cors_origins", ["http://127.0.0.1:5000", "http://localhost:5000"]
    )}},
)
logger = logging.getLogger(__name__)
from utils.security import init_security
init_security(app)
from product_api import bp as product_blueprint
app.register_blueprint(product_blueprint)
from workspace_api import bp as workspace_blueprint
app.register_blueprint(workspace_blueprint)
from risk_api import bp as risk_blueprint
app.register_blueprint(risk_blueprint)


def enqueue_request(kind, payload):
    from utils.security import repository
    from storage.jobs import JobQueue
    job_id = JobQueue(repository()).enqueue(kind, payload, owner_id=g.user['id'],
                                            idempotency_key=request.headers.get('Idempotency-Key'))
    return jsonify(success=True, data={"job_id": job_id, "status": "queued"}), 202


@app.before_request
def validate_query_window():
    if "days" in request.args or "end_date" in request.args:
        try:
            days = int(request.args.get("days", "30"))
            time_window(days, request.args.get("end_date"))
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "days 须为1～3660整数，end_date 须为有效日期"}), 400
    if request.method == 'GET' and request.path.startswith('/api/') and request.args.get('revision'):
        try:
            if get_data_loader().revision() != request.args['revision']:
                return jsonify(success=False, error='数据版本已更新，请刷新页面'), 409
            g.requested_revision = request.args['revision']
        except Exception:
            return jsonify(success=False, error='数据版本不可读取，未使用旧快照回填'), 503


@app.after_request
def verify_requested_revision(response):
    expected = getattr(g, 'requested_revision', None)
    if expected and response.status_code < 400:
        try:
            if get_data_loader().revision() != expected:
                return app.make_response((jsonify(success=False, error='读取期间数据已更新，请刷新页面'), 409))
        except Exception:
            return app.make_response((jsonify(success=False, error='无法校验数据版本，请重试'), 503))
        response.headers['X-Data-Revision'] = expected
    return response


def get_map_generator():
    """延迟加载 folium，使地图依赖缺失时其他 API 仍可启动。"""
    from visualization.map_gen import get_map_generator as factory
    return factory()

def _start_scheduler():
    """仅在实际启动服务时启用调度器，导入 Flask app 不产生网络副作用。"""
    _scheduler = get_scheduler()
    _scheduler.start()


def _start_boot_crawl():
    """服务启动后后台尝试采集一轮新闻；失败只记日志，不阻塞启动。

    仅在未启用嵌入式调度器时使用（嵌入式调度器首次启动已自带爬取），
    与定时任务共用爬取锁，不会并发重复请求同一站点。
    """
    def _worker():
        try:
            result = get_scheduler().run_crawl_once()
            logger.info("[Boot] 启动采集完成: %s 条，来源成功 %s 个",
                        result.get('count'), result.get('success'))
        except Exception as exc:  # 启动采集是尽力而为，不影响服务
            logger.warning("[Boot] 启动采集失败（不影响服务启动）: %s", type(exc).__name__)
        finally:
            try:
                from analyzer.alert_monitor import get_alert_monitor
                get_alert_monitor().check_history()
            except Exception:
                pass

    threading.Thread(target=_worker, name="boot-crawl", daemon=True).start()
    logger.info("[Boot] 已启动后台采集线程，服务可立即使用")


# ============================================================
# 页面路由（渲染 HTML 模板）
# ============================================================

@app.route("/")
def page_chat():
    """对话分析页面"""
    return render_template("chat.html")


@app.route("/map")
def page_map():
    """风险地图页面"""
    return render_template("map.html")


@app.route("/trend")
def page_trend():
    """趋势预测页面"""
    return render_template("trend.html")


@app.route("/dashboard")
def page_dashboard():
    """全国默认首页；旧高级筛选链接转入风险明细，保留公开查询。"""
    keys = ('days', 'end_date', 'region', 'source', 'revision')
    if any(key in request.args for key in keys):
        query = {key: request.args[key] for key in keys if key in request.args}
        query['from'] = 'overview'
        return redirect('/dashboard/indicators?' + urlencode(query))
    from utils.research_context import boundary_texture
    return render_template("dashboard.html", boundary_texture=boundary_texture())


@app.route('/dashboard/indicators')
@app.route('/dashboard/events')
@app.route('/dashboard/data')
@app.route('/spatial')
@app.route('/multimodal')
@app.route('/analysis/risk')
@app.route('/research/methodology')
@app.route('/research/history')
def page_research():
    """研究能力的二级入口；只渲染页面，不采集、不调用模型。"""
    pages = {
        '/dashboard/indicators': ('indicators', '风险与指标', 'Risk & Indicators', '日风险、贡献和多源研究面板分轨展示；缺测不补零，贡献不等于因果。'),
        '/dashboard/events': ('events', '事件与证据', 'Events & Evidence', '查看窗口内报道事件与原始出处；记录不等于已证实的独立现实事件。'),
        '/dashboard/data': ('data', '数据状态', 'Data Quality', '区分观测覆盖、采集运行和来源立场；它们不是结论真实性概率。'),
        '/spatial': ('spatial', '空间统计', 'Spatial Statistics', '地缘位势、空间自相关与局部检验；有效样本决定可报告边界。'),
        '/multimodal': ('multimodal', '多源对照', 'Multisource Observations', '完整月份对齐，年度原值独立展示；不合成或复制缺失观测。'),
        '/analysis/risk': ('risk', '风险解读', 'Risk Interpretation', '基于已保存观测解释分数构成并给出条件化建议；点击后才请求模型。'),
        '/research/methodology': ('methodology', '指标与计算方法', 'Methods & Provenance', '从原始资料到指标结果，说明筛选、聚合、版本与数据限制。'),
        '/research/history': ('history', '历史背景', 'Historical Context', '独立参考资料，不代表当前风险，也不用于回填当前观测。'),
    }
    view, title, eyebrow, description = pages[request.path]
    # 公共参数投影只读配置与已存版本，不把完整配置或原始批次传进模板。
    context = {}
    if view == 'methodology':
        from utils.research_context import method_context
        context = method_context()
    return render_template('research.html', view=view, title=title, eyebrow=eyebrow,
                           description=description, **context)


@app.route('/remote-sensing')
def page_remote_sensing():
    """遥感影像展示页面（VIIRS 夜光）。"""
    from visualization.viirs_renderer import list_available_months, status as viirs_status
    try:
        rs_status = viirs_status()
    except Exception as exc:
        logger.warning(f"[VIIRS] 状态检查失败: {exc}")
        rs_status = {'healthy': False, 'months_count': 0, 'missing': [], 'renderer_error': str(exc)}
    months = list_available_months()
    return render_template('remote_sensing.html', months=months, rs_status=rs_status)


@app.route("/graph")
def page_graph():
    """关系网络图谱页面（ECharts 力导向图）"""
    return render_template("graph.html")


# ============================================================
# API 接口
# ============================================================

@app.route("/health", methods=["GET"])
def health_check():
    """健康检查接口"""
    return jsonify({
        "status": "ok",
        "service": "缅甸地缘风险分析系统",
        "timestamp": datetime.now().isoformat()
    })


@app.route("/api/models", methods=["GET"])
def list_models():
    """
    可用模型列表接口

    返回 config.yaml 中 llm.available_models 配置，
    前端据此渲染模型选择下拉框。
    """
    try:
        cfg = load_config()
        llm_cfg = cfg.get("llm", {})
        models = llm_cfg.get("available_models", [])
        default_model = llm_cfg.get("model_name", "glm-4-flash")
        return jsonify({
            "success": True,
            "data": {
                "models": models,
                "default": default_model
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    文本分析接口

    请求体 (JSON):
    {
        "text": "缅甸军方与克钦独立军在掸邦北部发生武装冲突...",
        "instruction": "请分析该事件对中缅关系的影响",  // 可选
        "model": "glm-4-flash"  // 可选，指定分析模型
    }

    也支持 multipart/form-data 文件上传（.txt / .json / .csv）：
        - text_file: 文本文件（自动读取内容拼入 text）
        - model: 可选模型 ID

    响应 (JSON):
    {
        "success": true,
        "data": {
            "entities": {...},
            "sentiment": {...},
            "llm_analysis": {...},
            "risk_score": {...}
        }
    }
    """
    try:
        warnings = []

        # ------ 支持 JSON 和 multipart/form-data 两种请求 ------
        model_id = None
        if request.content_type and "multipart/form-data" in request.content_type:
            req_data = {}
            # 处理文件上传
            uploaded = request.files.get("text_file")
            if uploaded and uploaded.filename:
                content = uploaded.read().decode("utf-8", errors="replace")
                req_data["text"] = content
            else:
                req_data["text"] = request.form.get("text", "")
            model_id = request.form.get("model")
            req_data["instruction"] = request.form.get("instruction")
        else:
            req_data = request.get_json()
            if not req_data or not isinstance(req_data, dict):
                return jsonify({"success": False, "error": "请求体必须为 JSON 对象"}), 400
            model_id = req_data.get("model")

        if "text" not in req_data or not req_data.get("text"):
            return jsonify({"success": False, "error": "缺少 'text' 字段"}), 400

        text = req_data["text"]
        if not isinstance(text, str) or not text.strip():
            return jsonify({"success": False, "error": "'text' 必须为非空字符串"}), 400

        # 输入长度限制（防止 DoS）
        MAX_TEXT_LENGTH = 20000
        if len(text) > MAX_TEXT_LENGTH:
            return jsonify({
                "success": False,
                "error": f"文本过长 ({len(text)} 字符)，最大支持 {MAX_TEXT_LENGTH} 字符"
            }), 400

        instruction = req_data.get("instruction", None)
        if instruction is not None and not isinstance(instruction, str):
            return jsonify({"success": False, "error": "'instruction' 必须为字符串"}), 400
        MAX_INSTRUCTION_LENGTH = 2000
        if instruction and len(instruction) > MAX_INSTRUCTION_LENGTH:
            return jsonify({
                "success": False,
                "error": f"instruction 过长，最大支持 {MAX_INSTRUCTION_LENGTH} 字符",
            }), 400

        if app.config['SHARED_MODE'] and not getattr(g, 'task_execution', False):
            return enqueue_request('manual', {'text': text, 'instruction': instruction, 'model': model_id})

        # 1. 文本预处理
        loader = get_data_loader()
        cleaned_text = loader.clean_text(text)

        # 2. 命名实体识别
        try:
            ner = get_ner_extractor()
            entities = ner.extract_entities(cleaned_text)
        except Exception as e:
            entities = {"locations": [], "organizations": [], "persons": [], "events": []}
            warnings.append(f"NER 降级: {e}")
            logger.warning("NER 降级: %s", type(e).__name__)

        # 3. 情感分析（双语感知：中文 SnowNLP / 英文 VADER）
        try:
            sentiment_analyzer = get_sentiment_analyzer()
            sentiment_result = sentiment_analyzer.get_risk_sentiment(cleaned_text)
        except Exception as e:
            sentiment_result = {
                "sentiment_score": 0.5,
                "risk_score": 0.5,
                "risk_level": "medium",
                "source": "fallback",
            }
            warnings.append(f"情感分析降级: {e}")
            logger.warning("情感分析降级: %s", type(e).__name__)

        # 4. 大模型分析（使用 prompts.py 模板）
        llm_result = None
        try:
            llm = get_llm_client()
            llm_result = llm.analyze_news(cleaned_text, instruction, model=model_id)
            if llm_result.get("analysis_status") == "degraded":
                warnings.append(f"LLM 降级: {llm_result.get('error', '未知原因')}")
        except Exception as e:
            llm_result = build_degraded_result(f"LLM 分析失败: {e}")
            warnings.append(f"LLM 分析失败: {e}")

        # 5. 风险评分（0-100 分制）
        scorer = get_risk_scorer()
        # 从 config 读取冲突关键词（带兜底默认值）
        _kw_cfg = load_config().get("conflict_keywords", {})
        conflict_keywords_zh = _kw_cfg.get("zh", ["冲突", "战斗", "空袭", "武装", "交火", "爆炸", "袭击", "制裁"])
        conflict_keywords_en = _kw_cfg.get("en", ["conflict", "attack", "airstrike", "armed", "ceasefire",
                                "sanction", "coup", "refugee", "protest", "military"])
        text_lower = cleaned_text.lower()
        has_conflict = (
            any(kw in cleaned_text for kw in conflict_keywords_zh)
            or any(kw in text_lower for kw in conflict_keywords_en)
        )

        gdelt_metrics = None
        indicators = {"conflict_frequency": 1.0 if has_conflict else 0.0,
                      "sentiment_avg": sentiment_result.get("risk_score"),
                      "nightlight_change": None, "refugee_change": None, "event_severity": None}
        risk_result = scorer.calculate_risk_score(indicators)
        risk_result.update(run_kind="manual", gdelt_used=False,
                           scope="仅用户输入的文本，不代表全国当日风险")

        # 7. 保存分析结果
        analysis_record = {
            "text": cleaned_text[:200] + "...",
            "entities": entities,
            "sentiment": sentiment_result,
            "llm_analysis": llm_result,
            "risk_score": risk_result,
            "analyzed_at": utc_now().isoformat(),
            "run_kind": "manual", "algorithm_version": RISK_VERSION,
            "owner_id": getattr(g, "user", {}).get("id"), "shared": False,
            "run_id": getattr(g, "job_id", None)
        }
        try:
            analysis_id = loader.save_analysis_result(analysis_record)
            # 手工文本只保存独立分析快照，不写正式日风险。
        except Exception as e:
            warnings.append(f"分析结果持久化失败: {e}")
            logger.warning("分析结果持久化失败: %s", type(e).__name__)
            if app.config['SHARED_MODE']:
                return jsonify(success=False, error="分析结果保存失败，可重试任务"), 503
            analysis_id = None

        alert = None

        # 9. 诊断性归因分析
        diagnostic = None
        try:
            from analyzer.diagnostic import get_diagnostic_analyzer
            diag = get_diagnostic_analyzer()
            diagnostic = diag.diagnose(risk_result)
        except Exception as e:
            warnings.append(f"诊断分析不可用: {e}")
            logger.warning("诊断分析不可用: %s", type(e).__name__)

        return jsonify({
            "success": True,
            "data": {
                "analysis_id": analysis_id,
                "entities": entities,
                "sentiment": sentiment_result,
                "llm_analysis": llm_result,
                "risk_score": risk_result,
                "gdelt_metrics": gdelt_metrics if gdelt_metrics and gdelt_metrics.get("article_count", 0) > 0 else None,
                "alert": alert,
                "diagnostic": diagnostic,
                "warnings": warnings,
            }
        })

    except Exception as e:
        logger.error('/api/analyze 处理失败: %s', type(e).__name__)
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/chain", methods=["POST"])
def chain_analysis():
    """
    链式推理分析接口

    请求体: {"text": "...", "chain_depth": 2}  # depth: 1-4
    """
    try:
        req_data = request.get_json(silent=True)
        if not isinstance(req_data, dict):
            return jsonify({"success": False, "error": "请求体必须为对象"}), 400
        text = req_data.get("text", "")
        depth = req_data.get("chain_depth", 2)
        if isinstance(depth, bool) or not isinstance(depth, int) or not 1 <= depth <= 4:
            return jsonify({"success": False, "error": "chain_depth 必须为1～4整数"}), 400
        if not isinstance(text, str) or not text.strip() or len(text) > 20000:
            return jsonify({"success": False, "error": "缺少 text 字段"}), 400

        if app.config['SHARED_MODE'] and not getattr(g, 'task_execution', False):
            return enqueue_request('chain', req_data)
        from analyzer.chain_reasoner import get_chain_reasoner
        reasoner = get_chain_reasoner()
        model_id = req_data.get("model")
        result = reasoner.run_chain(text, depth=int(depth), model=model_id)
        if app.config['SHARED_MODE']:
            get_data_loader().save_analysis_result({**result, 'run_kind': 'manual',
                'owner_id': g.user['id'], 'run_id': getattr(g, 'job_id', None), 'shared': False})

        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/history", methods=["GET"])
def history_events():
    """
    历史事件查询接口

    参数: event_type, severity_min, year
    """
    try:
        from data.historical_events import get_historical_events
        he = get_historical_events()

        event_type = request.args.get("event_type", None)
        severity_min = request.args.get("severity_min", 0, type=int)
        year = request.args.get("year", None, type=int)

        events = he.get_events(event_type=event_type, severity_min=severity_min, year=year)
        stats = he.get_event_stats()
        markers = he.get_markers_for_chart()

        return jsonify({
            "success": True,
            "data": {
                "events": events,
                "stats": stats,
                "chart_markers": markers
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/multimodal", methods=["GET"])
def multimodal_alignment():
    """
    多模态时空对齐接口

    参数: months (默认12)
    返回: 对齐矩阵 + 相关性分析
    """
    try:
        from analyzer.multimodal_aligner import get_multimodal_aligner
        aligner = get_multimodal_aligner()
        try:
            if 'days' in request.args and 'months' in request.args:
                raise ValueError('days 与 months 只能选择一种窗口')
            end = business_date(request.args['end_date']) if 'end_date' in request.args else business_date()
            if 'days' in request.args:
                days = int(request.args['days'])
                start, _ = time_window(days, end)
                months = 12
            else:
                months = int(request.args.get('months', '12'))
                start = business_date(aligner.month_keys(months, end)[0] + '-01')
                days = (end - start).days + 1
        except (TypeError, ValueError) as exc:
            return jsonify(success=False, error=str(exc)), 400
        filters = {'days': days, 'end_date': end.isoformat(),
                   'region': request.args.get('region', 'MMR'), 'source': request.args.get('source') or None}
        observations = aligner.observations()
        aligned = aligner.align_monthly(months=months, end_date=end, start_date=start,
                                        region=filters['region'], source=filters['source'], observations=observations)
        annual = aligner.align_annual(**filters, observations=observations)
        correlations = aligner.compute_correlations(aligned)
        province_data = aligner.get_province_alignment(**filters)

        return jsonify({
            "success": True,
            "data": {
                "aligned": aligned,
                "annual": annual,
                "correlations": correlations,
                "province_alignment": province_data,
                "filters": filters,
                "metadata": {"requested_start": start.isoformat(), "requested_end": end.isoformat(),
                             "complete_months": len(aligned), "timezone": "Asia/Yangon",
                             "period_end_exclusive": True, "algorithm_version": "multimodal-v3",
                             "note": "只比较窗口内完整月；边缘残缺月及未结束月份不参与，年度观测不展开"}
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/viirs/months", methods=["GET"])
def viirs_months():
    """返回所有可用 VIIRS 夜光月度数据列表。"""
    try:
        from visualization.viirs_renderer import list_available_months
        months = list_available_months()
        return jsonify({"success": True, "data": {"months": months, "count": len(months)}})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/viirs/status", methods=["GET"])
def viirs_status_api():
    """遥感模块健康状态：数据目录、期数、缺月、渲染依赖。"""
    try:
        from visualization.viirs_renderer import status
        data = status()
        return jsonify({"success": True, "data": data}), (200 if data['healthy'] else 503)
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/viirs/series", methods=["GET"])
def viirs_series_api():
    """VIIRS 月度夜光实验序列（全国 MMR 或 GADM 省码）。

    实验口径：正值有效像元均值，cf_cvg=0 按缺测；异常月只标记不修正。
    不进入 risk-v2 正式评分；正式接入待 D1–D5 口径审定。
    首算约 90 秒（磁盘缓存后秒回）；VIIRS_ROOT 未配置返回 503。
    """
    try:
        from analyzer.viirs_indicators import get_series
        region = (request.args.get('region') or 'MMR').strip()
        if not re.fullmatch(r'[A-Za-z0-9._-]{2,16}', region):
            return jsonify(success=False, error='region 参数非法'), 400
        result = get_series(region)
        if result.get('status') == 'ok':
            return jsonify(success=True, data=result)
        if result.get('status') == 'bad_region':
            return jsonify(success=False, error=result.get('reason')), 400
        return jsonify(success=False, error=result.get('reason', '夜光序列不可用'), data=result), 503
    except Exception as e:
        logger.error('/api/viirs/series 失败: %s', type(e).__name__)
        return jsonify(success=False, error='夜光序列暂不可用'), 500


@app.route("/api/viirs/compare", methods=["GET"])
def viirs_compare_api():
    """夜光月度序列与冲突事件数的同屏对照（描述性，不进评分）。

    夜光侧为实验口径。事件侧两种口径，由 basis 切换：
    - gdelt（默认）：只统计 CAMEO 14-18 冲突码，且仅在该月确实有入库记录时才
      计为有效观测（没采到不等于 0 起）；受 180 天保留策略限制，历史月份是断的。
    - archive：人工标注历史事件档案（2020-2025，482 条），按中文事件类目判定冲突类，
      能凑出长窗口月度配对，但档案是精选汇编、只到国家级口径。
    相关系数附置换检验 p 值，不代表因果。
    """
    try:
        from analyzer.viirs_compare import build_archive_compare, build_compare
        from analyzer.viirs_indicators import get_series
        from analyzer.spatial_analysis import locate_event
        from data.event_store import get_event_store

        region = (request.args.get('region') or 'MMR').strip()
        if not re.fullmatch(r'[A-Za-z0-9._-]{2,16}', region):
            return jsonify(success=False, error='region 参数非法'), 400
        months = request.args.get('months', 48, type=int) or 48
        months = max(6, min(int(months), 96))
        basis = (request.args.get('basis') or 'gdelt').strip().lower()

        series = get_series(region)
        if series.get('status') != 'ok':
            return jsonify(success=False,
                           error=series.get('reason', '夜光序列不可用'),
                           data=series), 503

        if basis == 'archive':
            from data.historical_events import get_historical_events
            # 档案只到国家级：事件侧是全国计数，夜光侧就必须也用全国序列。
            # 拿省级夜光去配全国冲突数，相关系数算得出来但语义是错的。
            arc_series = series if region == 'MMR' else get_series('MMR')
            if arc_series.get('status') != 'ok':
                return jsonify(success=False,
                               error=arc_series.get('reason', '全国夜光序列不可用'),
                               data=arc_series), 503
            archive = get_historical_events().get_events()
            data = build_archive_compare(arc_series, archive, region='MMR', max_months=months)
            if region != 'MMR':
                data['region_note'] = ('档案口径只到国家级：已改用全国夜光序列配全国档案计数，'
                                       f'请求的 region={region} 未生效')
            return jsonify(success=True, data=data)

        events = get_event_store().load(days=months * 31 + 40,
                                        end_date=request.args.get('end_date'))
        if region != 'MMR':
            events = [e for e in events if locate_event(e)[0] == region]
        data = build_compare(series, events, region=region, max_months=months)
        return jsonify(success=True, data=data)
    except Exception as e:
        logger.error('/api/viirs/compare 失败: %s', type(e).__name__)
        return jsonify(success=False, error='夜光与事件对照暂不可用'), 500


@app.route("/api/viirs/image", methods=["GET"])
def viirs_image():
    """
    渲染 VIIRS 夜光图像。

    参数:
        month: 月份（YYYY-MM 或 YYYYMM），默认最新
        format: 'web'（base64 JSON + 像元统计）、'png'（直接返回图片，可加 size=thumb）
                或 'hd'（PNG 文件下载），默认 web
        dpi: 分辨率（web 默认 120，限 60–200；hd 默认 300，限 150–300）
    """
    try:
        from visualization.viirs_renderer import (list_available_months, normalize_month, render_meta,
                                                  render_thumbnail, render_to_base64, render_viirs)
        month = request.args.get('month', '').strip()
        fmt = request.args.get('format', 'web')
        dpi = request.args.get('dpi', type=int)
        if fmt not in ('web', 'png', 'hd'):
            return jsonify({"success": False, "error": f"不支持的 format: {fmt}"}), 400

        # 默认使用最新月份
        if not month:
            months = list_available_months()
            if not months:
                return jsonify({"success": False, "error": "无可用 VIIRS 数据"}), 404
            month = months[-1]
        ym = normalize_month(month)
        if not ym:
            return jsonify({"success": False, "error": f"月份格式无效: {month}（应为 YYYY-MM）"}), 400
        month = f"{ym[:4]}-{ym[4:]}"

        if fmt == 'hd':
            # 高清 PNG 文件下载
            hd_dpi = min(max(dpi or 300, 150), 300)
            png_bytes = render_viirs(month, dpi=hd_dpi, figsize=(14, 11))
            return Response(png_bytes, mimetype='image/png',
                            headers={'Content-Disposition': f'attachment; filename=VIIRS_Myanmar_{ym}_HD.png',
                                     'Cache-Control': 'public, max-age=86400'})
        web_dpi = min(max(dpi or 120, 60), 200)
        if fmt == 'png':
            if request.args.get('size') == 'thumb':
                png_bytes = render_thumbnail(month, dpi=min(web_dpi, 100))
            else:
                png_bytes = render_viirs(month, dpi=web_dpi)
            return Response(png_bytes, mimetype='image/png',
                            headers={'Cache-Control': 'public, max-age=86400'})
        # Web 内联 base64
        data_uri = render_to_base64(month, dpi=web_dpi)
        return jsonify({"success": True, "data": {"month": month, "image": data_uri,
                                                  "meta": render_meta(month)}})
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception as e:
        logger.exception("[VIIRS] 渲染失败")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/geo_potential", methods=["GET"])
def geo_potential():
    """
    地缘位势评估接口 (距离加权模型 + 空间自相关)

    返回: 各省位势评分、Moran's I、风险热点
    """
    try:
        from analyzer.geo_potential import get_geo_potential_analyzer
        analyzer = get_geo_potential_analyzer()
        provinces = _build_province_risk_data()
        result = analyzer.full_analysis({r['province']: r['risk_score'] for r in provinces})
        result['observation_metadata'] = [{k: v for k, v in r.items() if k != 'events'} for r in provinces]
        if request.args.get('local') == '1':
            from analyzer.spatial_analysis import spatial_autocorrelation_report
            result['spatial_report'] = spatial_autocorrelation_report(provinces)
        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/sources/health", methods=["GET"])
def sources_health():
    """
    数据源健康状态接口

    返回: 各数据源最近爬取的成功率/状态(healthy/degraded/dead)/最近明细
    只展示当前仍在采集的源：已停用或已移除的源保留历史记录但不再出现在面板。
    """
    try:
        from data.source_health import get_source_health_tracker
        from utils.source_meta import stance_of
        health = get_source_health_tracker().get_health()
        active = _active_source_names()
        data = {}
        for name, item in health.items():
            if name not in active:
                continue
            # 附信源立场（仅展示，不影响成功/失败判定）
            data[name] = {**item, 'stance': stance_of(name)}
        return jsonify({"success": True, "data": data,
                        "active_count": len(active), "active_sources": sorted(active)})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


def _active_source_names() -> set:
    """当前仍在采集的源名集合：核心采集器 + config.yaml 中启用的 RSS 源。"""
    names = {'缅甸缅华网', 'The Irrawaddy', 'GDELT',
             'World Bank 经济指标', 'World Bank 夜光代理'}
    from utils.product_features import enabled
    if enabled('un_news'):
        names.add('UN News 中文')
    try:
        for feed in (load_config().get('rss_feeds') or {}).values():
            if isinstance(feed, dict) and feed.get('enabled', True) and feed.get('name'):
                names.add(feed['name'])
    except Exception:
        pass
    return names


@app.route("/api/risk/explain", methods=["POST"])
def risk_explain():
    """风险成因解读：只读正式日指标，解释分数构成并给条件化建议（默认 GLM-4-Flash）。"""
    try:
        data = request.get_json(silent=True)
        if data is not None and not isinstance(data, dict):
            return jsonify({"success": False, "error": "请求体必须为对象"}), 400
        data = data or {}
        date = data.get('date')
        if date is not None and (not isinstance(date, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date)):
            return jsonify({"success": False, "error": "date 须为 YYYY-MM-DD"}), 400
        model = data.get('model')
        if model is not None and not isinstance(model, str):
            return jsonify({"success": False, "error": "model 必须为字符串"}), 400
        from analyzer.risk_explainer import explain_risk
        result = explain_risk(date=date, model=model)
        if result.get('status') == 'no_data':
            return jsonify({"success": False, "error": result.get('reason')}), 404
        return jsonify({"success": True, "data": result})
    except Exception as e:
        logger.error('/api/risk/explain 处理失败: %s', type(e).__name__)
        return jsonify({"success": False, "error": "风险解读暂不可用"}), 500


@app.route("/api/diagnostic", methods=["GET"])
def diagnostic_analysis():
    """
    诊断性分析接口 (驱动机制归因 + 上升原因详解 + 未来风险预警)

    参数: days (变化归因窗口, 默认14), ahead (未来预测天数, 默认7)
    返回: 变化归因 + rise_explanation(上升原因详解) + future_outlook(未来预警)
    """
    try:
        from analyzer.diagnostic import get_diagnostic_analyzer
        diag = get_diagnostic_analyzer()
        days = int(request.args.get('days', '14'))
        ahead = int(request.args.get('ahead', '7'))
        if request.args.get('source'):
            return jsonify(success=False, error='贡献比较使用已保存的综合日指标，不支持将单来源子集当综合评分'), 400
        result = diag.explain_and_forecast(days=days, days_ahead=ahead,
                                          end_date=request.args.get('end_date'), region=request.args.get('region', 'MMR'))
        result['revision'] = get_data_loader().revision()
        return jsonify({"success": True, "data": result})
    except ValueError as e:
        return jsonify(success=False, error=str(e)), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/alert", methods=["GET"])
def alert_status():
    """
    预警状态查询接口

    返回: 当前预警等级、活跃预警数、历史记录
    """
    try:
        from analyzer.alert_monitor import get_alert_monitor
        monitor = get_alert_monitor()

        end_date = request.args.get('end_date')
        region = request.args.get('region', 'MMR')
        if request.args.get('source'):
            return jsonify(success=False, error='正式预警按区域综合指标计算，不支持单来源预警'), 400
        status = monitor.get_current_status(end_date=end_date, region=region)
        history = monitor.get_alert_history(limit=20, end_date=end_date, region=region)
        thresholds = monitor.get_threshold_lines()

        return jsonify({
            "success": True,
            "data": {
                "status": status,
                "history": history,
                "thresholds": thresholds
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/alert/acknowledge", methods=["POST"])
def acknowledge_alert():
    """确认预警"""
    try:
        from analyzer.alert_monitor import get_alert_monitor
        monitor = get_alert_monitor()
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not isinstance(body.get('alert_id'), str) or not body['alert_id']:
            return jsonify(success=False, error='alert_id 必须是非空字符串'), 400
        success = monitor.acknowledge_alert(body['alert_id'], user_id=getattr(g, 'user', {}).get('id'))
        return jsonify({"success": success}), 200 if success else 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/gdelt", methods=["GET"])
def gdelt_events():
    """
    GDELT 事件数据查询接口

    查询参数:
        - days: 查询最近多少天（默认 7）

    响应: JSON 格式
    {
        "success": true,
        "data": {
            "article_count": int,
            "conflict_count": int,
            "conflict_frequency": float,
            "avg_tone_risk": float,
            "avg_severity": float,
            "max_severity": float,
            "event_summary": {...},
            "top_locations": [...]
        }
    }
    """
    try:
        days = request.args.get("days", 7, type=int)

        from data.gdelt_files import compute_metrics_from_events
        from analyzer.risk_scorer import get_geo_risk_scorer
        loader = get_data_loader()
        revision = loader.revision()
        events = [e for e in _query_events(days) if e.get('source', 'gdelt') == 'gdelt']
        metrics = compute_metrics_from_events(events)
        # risk-v3：组长九指标三层体系加权风险分（稀疏双边指标缺测时按有效权重动态归一）
        metrics['geo_risk'] = get_geo_risk_scorer().compute_event_risk(events)
        start, end = time_window(days, request.args.get('end_date'))
        dates = sorted({e['date'] for e in events})
        metrics['metadata'] = {
            'requested_start': start.isoformat(), 'requested_end': end.isoformat(),
            'end_exclusive': True, 'actual_start': dates[0] if dates else None,
            'actual_end': dates[-1] if dates else None, 'valid_days': len(dates),
            'coverage': len(dates) / days, 'coverage_note': '有事件记录日占比，不是采集完整率',
            'sources': ['gdelt'] if events else [], 'timezone': 'Asia/Yangon',
            'latest_observation': dates[-1] if dates else None, 'revision': revision,
            'quality': '事件规则派生指标，未做独立事件核验', 'unit': '比例/规则烈度（0～1）'}
        if loader.revision() != revision:
            return jsonify(success=False, error='读取期间数据已更新，请重试'), 409
        return jsonify(success=True, data=metrics)
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/scheduler", methods=["GET", "POST"])
def scheduler_control():
    """
    调度器控制接口

    GET  - 查看调度器状态
    POST - 手动触发任务
        Body: {"action": "crawl" | "gdelt" | "analysis" | "status"}
    """
    try:
        if app.config['SHARED_MODE']:
            if request.method == "GET":
                return jsonify(success=True, data={"mode": "independent_worker", "embedded": False})
            body = request.get_json(silent=True) or {}
            action = body.get("action") if isinstance(body, dict) else None
            if action in {"crawl", "analysis"}:
                return enqueue_request('pipeline', {'source_mode': 'live' if action == 'crawl' else 'existing', 'include_llm': False})
            if action in {"gdelt", "nightlight", "economic"}:
                return enqueue_request(action, {})
            return jsonify(success=False, error="未知任务"), 400
        scheduler = get_scheduler()

        if request.method == "GET":
            return jsonify({
                "success": True,
                "data": scheduler.get_status()
            })

        # POST: 手动触发
        body = request.get_json() or {}
        action = body.get("action", "status")

        if action == "crawl":
            scheduler.trigger_crawl()
            return jsonify({"success": True, "message": "爬取任务已触发"})
        elif action == "gdelt":
            scheduler.trigger_gdelt()
            return jsonify({"success": True, "message": "GDELT 查询已触发"})
        elif action == "analysis":
            scheduler.trigger_analysis()
            return jsonify({"success": True, "message": "分析流水线已触发"})
        elif action == "nightlight":
            scheduler.trigger_nightlight()
            return jsonify({"success": True, "message": "夜光数据刷新已触发"})
        elif action == "economic":
            scheduler.trigger_economic()
            return jsonify({"success": True, "message": "经济数据刷新已触发"})
        else:
            return jsonify({
                "success": True,
                "data": scheduler.get_status()
            })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/map", methods=["GET"])
def risk_map():
    """
    省级风险地图接口

    查询参数:
        - days: 查询最近多少天的数据（默认 7）
        - mode: choropleth=分级填色（默认） / hybrid=风险圆点+省界描边高亮

    响应: HTML 字符串（带 5 分钟 HTML 缓存，模式切换秒开）
    """
    try:
        days = request.args.get("days", 7, type=int)
        mode = request.args.get("mode", "choropleth")

        def _build():
            risk_data = _build_province_risk_data()
            map_gen = get_map_generator()
            if mode == "hybrid":
                return map_gen.generate_risk_hybrid_map(risk_data)
            return map_gen.generate_heatmap(risk_data)

        html = _cached_map_html(f"risk:{mode}:{days}", 300, _build)
        return Response(html, mimetype="text/html", headers={'X-Data-Revision': g.map_revision})

    except SnapshotChanged as e:
        return jsonify(success=False, error=str(e)), 409
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/map/unified", methods=["GET"])
def unified_map():
    """
    统一地图接口（自定义图层面板版）

    单张地图内含全部可叠加图层（分级填色/圆点光晕/事件密度 KDE/
    省界/国界），由前端图层面板控制开关、互斥与透明度，
    支持风险与事件密度的叠加对比分析。

    查询参数:
        - days: 统计窗口（默认 7）

    响应: HTML 字符串（带 5 分钟 HTML 缓存）
    """
    try:
        days = request.args.get("days", 7, type=int)
        compact = request.args.get('compact', '0') == '1'

        def _build():
            map_gen = get_map_generator()

            # 省级风险数据
            risk_data = _build_province_risk_data()

            # KDE 密度（来自事件累积库，库空时尝试首次填充）
            density = None
            try:
                events = _query_events(days)
                if events and not compact:
                    from analyzer.event_density import (
                        get_event_density_analyzer)
                    cand = get_event_density_analyzer().compute(
                        events, days=days, end_date=request.args.get('end_date'))
                    if not cand.get("degraded"):
                        density = cand
            except Exception as e:
                logger.warning(f"[Map] KDE 密度准备失败: {e}")

            if not risk_data and density is None and not compact:
                return map_gen.generate_default_map()
            return map_gen.generate_unified_map(
                risk_data, density, days=days, compact=compact)

        html = _cached_map_html(f"unified:{days}:compact={compact}", 300, _build)
        return Response(html, mimetype="text/html", headers={'X-Data-Revision': g.map_revision})

    except SnapshotChanged as e:
        return jsonify(success=False, error=str(e)), 409
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/map/events", methods=["GET"])
def event_density_map():
    """
    事件密度（KDE）地图接口

    基于 GDELT 事件经纬度的加权核密度估计，叠加 GADM 真实边界。
    数据来自事件累积库（逐轮增量积累，支持 7/14/30/90 天窗口）；
    库为空时自动触发一次 CSV 全量拉取填充。

    查询参数:
        - days: 统计窗口（默认 7，按事件日期过滤）

    响应: HTML 字符串（带 10 分钟 HTML 缓存，模式切换秒开）
    """
    try:
        days = request.args.get("days", 7, type=int)

        def _build():
            events = _query_events(days)
            map_gen = get_map_generator()
            if not events:
                return map_gen.generate_notice_map("所选窗口暂无事件记录，未回填旧数据")
            from analyzer.event_density import get_event_density_analyzer
            density = get_event_density_analyzer().compute(events, days=days, end_date=request.args.get('end_date'))
            if density.get("degraded"):
                return map_gen.generate_notice_map(density["degraded"])
            return map_gen.generate_event_density_map(density, days=days)

        html = _cached_map_html(f"events:{days}", 600, _build)
        return Response(html, mimetype="text/html", headers={'X-Data-Revision': g.map_revision})

    except SnapshotChanged as e:
        return jsonify(success=False, error=str(e)), 409
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/map/news_points", methods=["GET"])
def map_news_points():
    """新闻地名提及点（实验图层）：NER 地名反查 gazetteer，唯一命中才落点。

    语义为"新闻提及地点"，不是事件发生地；与 GDELT 事件图层独立、不混算。
    国家级提及（缅甸/中国等）与多地名歧义新闻不落点，统计在 stats 中如实报告。
    """
    try:
        days = request.args.get("days", 30, type=int)
        from analyzer.news_geocoder import geocode_news_list
        from utils.data_contract import business_date, time_window, FORMAL_MODES
        start, end = time_window(days, request.args.get('end_date'))
        source = request.args.get('source') or None
        rows = []
        for row in get_data_loader().load_raw_news():
            if not isinstance(row, dict) or row.get('run_kind', 'existing') not in FORMAL_MODES:
                continue
            day = business_date(row.get('published_at') or row.get('pub_time'))
            if day is None or not start <= day < end:
                continue
            if source and row.get('source') != source:
                continue
            rows.append(row)
        result = geocode_news_list(rows)
        result['window'] = {'days': days, 'start': start.isoformat(), 'end': end.isoformat(),
                            'end_exclusive': True}
        result['revision'] = get_data_loader().revision()
        return jsonify(success=True, data=result)
    except Exception as e:
        logger.error('/api/map/news_points 失败: %s', type(e).__name__)
        return jsonify(success=False, error='新闻地名图层暂不可用'), 500


@app.route("/api/bilateral", methods=["GET"])
def bilateral_relations():
    """双边关系三层聚合（实验面板，只读不评分）。

    动态层：GDELT 五项关系/结构指标（risk-v3 实验口径，描述性非因果）；
    结构层：中缅贸易精编数据（data/static/bilateral_trade.json，带来源与置信度）；
    政策层："政策监测-*"查询组新闻时间线（Google News 聚合，需代理）。
    """
    try:
        import json as _json
        import os as _os
        days = request.args.get('days', 30, type=int)
        from analyzer.geo_indicators import compute_geo_indicators, INDICATOR_NAMES
        from utils.data_contract import business_date, time_window
        events = [e for e in _query_events(days) if e.get('source', 'gdelt') == 'gdelt']
        geo = compute_geo_indicators(events)
        keys = ('china_myanmar_relation', 'neighbor_relation', 'western_relation',
                'china_us_rivalry', 'intl_sanction')
        dynamic = {k: {**geo['indicators'][k], 'name_zh': INDICATOR_NAMES.get(k, k)} for k in keys}

        trade_path = _os.path.join(app.root_path, 'data', 'static', 'bilateral_trade.json')
        trade = None
        if _os.path.isfile(trade_path):
            with open(trade_path, encoding='utf-8') as f:
                trade = _json.load(f)

        start, end = time_window(days, request.args.get('end_date'))
        from utils.policy_watch import CATEGORY_ZH, classify_policy, summarize_policy
        policy = []
        for row in get_data_loader().load_raw_news():
            if not isinstance(row, dict) or not str(row.get('source', '')).startswith('政策监测'):
                continue
            day = business_date(row.get('published_at') or row.get('pub_time'))
            if day is None or not start <= day < end:
                continue
            title = str(row.get('title', ''))[:150]
            policy.append({'date': day.isoformat(), 'title': title,
                           'source': row.get('source'), 'url': row.get('url', ''),
                           'category': classify_policy(title)})
        policy.sort(key=lambda p: p['date'], reverse=True)
        # 周度节奏按全部命中条目统计，不能先截成 20 条再聚（会把只出现过一次的周次丢掉）
        summary = summarize_policy(policy)
        summary['category_names'] = CATEGORY_ZH

        return jsonify(success=True, data={
            'dynamic': {'indicators': dynamic, 'event_count': geo['event_count'],
                        'algorithm_version': geo['algorithm_version'], 'window_days': days,
                        'note': geo.get('note', '')},
            'structure': trade,
            'policy': {'count': len(policy), 'items': policy[:20], **summary},
            'revision': get_data_loader().revision(),
            'note': '动态层为 GDELT 实验口径（描述性非因果）；结构层为精编官方数据仅展示不进评分；'
                    '政策层为查询组聚合（类别为标题关键词判定，仅供参考），未命中时为空不代表无政策动态。'})
    except Exception as e:
        logger.error('/api/bilateral 失败: %s', type(e).__name__)
        return jsonify(success=False, error='双边关系面板暂不可用'), 500


@app.route("/api/trend", methods=["GET"])
def trend():
    """
    趋势分析接口

    查询参数:
        - days: 查询最近多少天的数据（默认 30）
        - chart: 是否返回图表数据（默认 true）

    响应格式（README 规范）:
    {
        "dates": ["2026-01-01", ...],
        "history": [45.2, 48.1, ...],
        "forecast": [50.3, 51.0, ...]
    }
    """
    try:
        days = request.args.get("days", 30, type=int)
        include_chart = request.args.get("chart", "true").lower() == "true"
        warnings = []

        loader = get_data_loader()
        revision = loader.revision()
        end_date = (business_date(request.args['end_date']) if 'end_date' in request.args else business_date()).isoformat()
        region = request.args.get("region", "MMR")
        source = request.args.get('source') or None
        domain = request.args.get('domain', 'observed')
        if domain not in {'observed', 'legacy'}:
            return jsonify(success=False, error='domain 须为 observed 或 legacy'), 400
        legacy = domain == 'legacy'
        history = loader.load_risk_history(days=days, end_date=end_date, region=region, include_legacy=legacy) if not source else []
        if source:
            warnings.append('来源子集尚未重算日风险，综合风险留空；报告仅列出该来源的事件。')
        dates, scores = calendar_series(history, days, end_date)
        metadata = coverage_metadata(history, days, end_date, region=region,
                                     data_domain="legacy" if legacy else "observed",
                                     algorithm_version="legacy" if legacy else RISK_VERSION,
                                     read_errors=getattr(loader, "last_read_errors", []))

        # 趋势分析
        trend_analyzer = get_trend_analyzer()
        trend_result = trend_analyzer.full_analysis(scores, dates=dates)

        # 预测（使用 trend.py 的完整线性回归外推，取代 _simple_forecast）
        forecast_result = trend_analyzer.forecast(scores, days_ahead=7, dates=dates)
        if legacy:
            forecast_result.update(forecast=[], interval=None, backtest=None, status="legacy", reason="旧版快照不作正式预测")

        # 异常检测
        anomalies = trend_analyzer.detect_anomalies(scores) if not legacy else []
        for anomaly in anomalies:
            anomaly["date"] = dates[anomaly["index"]]

        result = {
            "dates": dates,
            "history": scores,
            "forecast": forecast_result["forecast"],
            "forecast_meta": {k: v for k, v in forecast_result.items() if k != "forecast"},
            "metadata": metadata,
            "revision": revision,
            "filters": {"days": days, "end_date": end_date, "region": region, "source": source, "domain": domain},
            "report_available": not legacy,
            "trend_analysis": trend_result,
            "anomalies": anomalies
        }

        # 添加预警阈值参考线
        try:
            from analyzer.alert_monitor import get_alert_monitor
            monitor = get_alert_monitor()
            result["threshold_lines"] = monitor.get_threshold_lines()
        except Exception as e:
            warnings.append(f"预警阈值不可用: {e}")
            logger.warning("预警阈值不可用: %s", e)

        # 添加历史事件标注
        try:
            from data.historical_events import get_historical_events
            he = get_historical_events()
            result["event_markers"] = [marker for marker in he.get_markers_for_chart()
                                       if marker.get('coord', [None])[0] in dates] if region == 'MMR' and not source else []
        except Exception as e:
            warnings.append(f"历史事件标注不可用: {e}")
            logger.warning("历史事件标注不可用: %s", e)

        # 生成图表数据
        if include_chart:
            chart_gen = get_chart_generator()
            chart_data = chart_gen.generate_trend_data(
                dates=dates,
                scores=scores,
                moving_avg=trend_result.get("moving_average", []),
                forecast=forecast_result.get("forecast", []),
                forecast_meta=result.get("forecast_meta"),
                threshold_lines=result.get("threshold_lines"),
                event_markers=result.get("event_markers")
            )
            result["chart_data"] = chart_data

        result["warnings"] = warnings
        if loader.revision() != revision:
            raise SnapshotChanged('读取趋势期间数据已更新，请刷新后重试')
        return jsonify({"success": True, "data": result})

    except SnapshotChanged as e:
        return jsonify(success=False, error=str(e)), 409
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
# 知识图谱接口
# ============================================================

@app.route("/api/kg/query", methods=["GET"])
def kg_query():
    """
    知识图谱查询接口

    参数: entity (实体名), max_nodes (最大节点数, 默认30)
    """
    try:
        entity = request.args.get("entity", None)
        max_nodes = request.args.get("max_nodes", 30, type=int)

        if request.args.get('region', 'MMR') != 'MMR':
            return jsonify(success=False, error='图谱提及关系尚未关联明确事件区域，不能按任意提及地名筛选'), 400
        filters = {'max_nodes': max_nodes, 'days': request.args.get('days', 30, type=int),
                   'end_date': request.args.get('end_date'), 'source': request.args.get('source') or None,
                   'domain': request.args.get('domain', 'observed')}
        if not 1 <= max_nodes <= 500 or filters['domain'] not in {'observed', 'demo', 'legacy'}:
            return jsonify(success=False, error='无效图谱节点上限或数据域'), 400
        kg = get_knowledge_graph()
        if entity:
            data = kg.query_entities(entity, **filters)
        else:
            data = kg.get_graph_data_for_vis(**filters)

        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/kg/seed", methods=["POST"])
def kg_seed():
    """知识图谱种子数据填充 (仅当 Neo4j 启用时有效)"""
    try:
        from data.kg_seeder import KGSeeder
        seeder = KGSeeder()
        result = seeder.seed_all()
        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/network", methods=["GET"])
def network_analysis():
    """
    关系网络分析接口 (NetworkX)

    返回: 中心性指标、关键行为体、社区结构
    """
    try:
        from analyzer.network_analyzer import get_network_analyzer
        analyzer = get_network_analyzer()
        loader = get_data_loader()
        revision = loader.revision()
        domain = request.args.get('domain', 'observed')
        if domain not in {'observed', 'demo'}:
            return jsonify(success=False, error='网络数据域须为 observed 或 demo'), 400
        result = analyzer.analyze(days=request.args.get('days', 30, type=int),
            end_date=request.args.get('end_date'), region=request.args.get('region', 'MMR'),
            source=request.args.get('source') or None, domain=domain)
        if loader.revision() != revision:
            return jsonify(success=False, error='读取网络期间数据已更新，请重试'), 409
        result['revision'] = revision
        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/network/actors", methods=["GET"])
def network_actors():
    """八节点国家行为体关系网络（actor-network-v1）。

    有向加权（Goldstein 报道量加权净值），分合作/冲突层；输出不进入风险合成。
    """
    try:
        from analyzer.network_analyzer import build_actor_network
        days = request.args.get("days", 30, type=int)
        events = [e for e in _query_events(days) if e.get('source', 'gdelt') == 'gdelt']
        result = build_actor_network(events, include_centrality=True)
        result['metadata']['event_count'] = len(events)
        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
# 报告生成接口
# ============================================================

@app.route("/api/report", methods=["GET"])
def generate_report():
    """
    自动化结构化报告生成接口

    查询参数:
        - format: html | docx (默认 html)
        - days: 分析最近多少天 (默认 30)

    响应:
        - html: 返回 HTML 页面
        - docx: 返回 docx 文件下载
    """
    try:
        fmt = request.args.get("format", "html").lower()
        days = request.args.get("days", 30, type=int)

        if request.args.get('domain', 'observed') != 'observed':
            return jsonify(success=False, error='正式报告不支持旧版或演示数据域'), 400
        if fmt not in {'html', 'docx', 'json'}:
            return jsonify(success=False, error='format 须为 html、docx 或 json'), 400
        generator = get_report_generator()
        snapshot = generator.build_snapshot(days=days, end_date=request.args.get('end_date'),
            region=request.args.get('region', 'MMR'), source=request.args.get('source') or None,
            expected_revision=request.args.get('revision'))
        if fmt == 'json':
            return jsonify(success=True, data=snapshot)
        if fmt == "docx":
            docx_bytes = generator.generate_docx_report(snapshot=snapshot)
            return Response(
                docx_bytes,
                mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                headers={"Content-Disposition": f"attachment; filename=myanmar_risk_report_{days}d.docx",
                         "X-Snapshot-ID": snapshot['snapshot_id']}
            )
        else:
            html = generator.generate_html_report(snapshot=snapshot)
            return Response(html, mimetype="text/html", headers={'X-Snapshot-ID': snapshot['snapshot_id']})

    except SnapshotChanged as e:
        return jsonify(success=False, error=str(e)), 409
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
# 辅助函数
# ============================================================

# 地图 HTML 缓存（生成一张 folium 地图需数秒，缓存后模式切换秒开）
_MAP_HTML_CACHE = {}
_map_cache_lock = threading.Lock()


def _cached_map_html(key: str, ttl: int, builder) -> str:
    """
    带 TTL 的地图 HTML 缓存

    :param key: 缓存键（如 "risk:7" / "events:7"）
    :param ttl: 有效期（秒）
    :param builder: 未命中时调用的生成函数
    :return: HTML 字符串
    """
    import time as _time
    loader = get_data_loader()
    revision = loader.revision()
    if request.args.get('revision') and request.args['revision'] != revision:
        raise SnapshotChanged('地图数据已更新，请刷新后重试')
    g.map_revision = revision
    key = (key, revision, request.args.get('end_date') or business_date().isoformat(), tuple(sorted(request.args.items())))
    now = _time.time()
    with _map_cache_lock:
        hit = _MAP_HTML_CACHE.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
    html = builder()  # 生成在锁外，避免阻塞其他请求
    if loader.revision() != revision:
        raise SnapshotChanged('地图生成期间数据已更新，请重试')
    with _map_cache_lock:
        _MAP_HTML_CACHE[key] = (now, html)
        # 限制缓存条目数（不同 days 参数组合有限，简单清理即可）
        if len(_MAP_HTML_CACHE) > 20:
            oldest = min(_MAP_HTML_CACHE, key=lambda k: _MAP_HTML_CACHE[k][0])
            _MAP_HTML_CACHE.pop(oldest, None)
    return html


def _query_events(days=30):
    from data.event_store import get_event_store
    from analyzer.spatial_analysis import unique_events, locate_event
    end_date = request.args.get('end_date')
    events = unique_events(get_event_store().load(days=days, end_date=end_date), days, end_date,
                           source=request.args.get('source') or None)
    region = request.args.get('region', 'MMR')
    return events if region == 'MMR' else [e for e in events if locate_event(e)[0] == region]


def _build_province_risk_data(history=None) -> list:
    """保留兼容入口；全国历史分不得投射成省级观测。"""
    from analyzer.spatial_analysis import aggregate_provinces
    days = request.args.get('days', 7, type=int)
    return aggregate_provinces(_query_events(days), days, request.args.get('end_date'))


@app.get('/api/regions')
def region_observations():
    from analyzer.spatial_analysis import morans_i
    data = _build_province_risk_data()
    return jsonify(success=True, data={'regions': data, 'spatial_statistics': morans_i(data),
                   'metric': '已定位事件规则烈度均值；非全国日风险、非发生概率',
                   'filters': dict(request.args), 'revision': get_data_loader().revision()})


# ---- 格网空间自相关（老师意见：格网化使样本达 40+；PySAL esda + 手写交叉验证）----
_GRID_REPORT_CACHE = {}
_GRID_CACHE_TTL = 600


def _grid_report_cached(days, end_date, source, cell_km):
    import time as _t
    key = (days, end_date, source, cell_km)
    hit = _GRID_REPORT_CACHE.get(key)
    if hit and _t.time() - hit[0] < _GRID_CACHE_TTL:
        return hit[1]
    from analyzer.grid_spatial import grid_spatial_report
    from analyzer.spatial_analysis import aggregate_provinces, morans_i
    events = _query_events(days)
    rep = grid_spatial_report(events, days=days, end_date=end_date, source=source, cell_km=cell_km)
    prov = morans_i(aggregate_provinces(events, days, end_date))
    rep['province_comparison'] = {'sample_count': prov.get('sample_count'), 'moran_i': prov.get('moran_i'),
                                  'p_value': prov.get('p_value'), 'status': prov.get('status'),
                                  'note': '省级样本少、检验功效低；格网为主口径'}
    _GRID_REPORT_CACHE[key] = (_t.time(), rep)
    return rep


@app.get('/api/spatial/grid')
def spatial_grid():
    """格网空间自相关：全局 Moran's I + Geary's C（I/C、期望、Z、p）+ 局部 LISA，附省级对照。"""
    days = request.args.get('days', 30, type=int)
    cell_km = request.args.get('cell_km', 50, type=int)
    if cell_km not in (25, 50, 100):
        return jsonify(success=False, error='cell_km 须为 25/50/100'), 400
    try:
        rep = _grid_report_cached(days, request.args.get('end_date'),
                                  request.args.get('source') or None, cell_km)
        return jsonify(success=True, data=rep)
    except Exception as e:
        logger.error('/api/spatial/grid 失败: %s', type(e).__name__)
        return jsonify(success=False, error='格网空间分析暂不可用'), 500


@app.get('/api/spatial/grid/map')
def spatial_grid_map():
    """格网 LISA 聚类图 HTML（供 iframe 嵌入）。"""
    days = request.args.get('days', 30, type=int)
    cell_km = request.args.get('cell_km', 50, type=int)
    if cell_km not in (25, 50, 100):
        return 'cell_km 须为 25/50/100', 400
    try:
        rep = _grid_report_cached(days, request.args.get('end_date'),
                                  request.args.get('source') or None, cell_km)
        from analyzer.grid_spatial import build_grid
        from visualization.map_gen import render_grid_lisa_map
        cells, _, _ = build_grid(cell_km)
        return render_grid_lisa_map(cells, rep)
    except Exception as e:
        logger.error('/api/spatial/grid/map 失败: %s', type(e).__name__)
        return '格网地图暂不可用', 500


# ============================================================
# 文献知识库接口（一期：元数据检索；源表属私密资料，索引本地缓存）
# ============================================================

def _kb_limit(default=None, cap=200):
    """检索条数：显式传参 > config 的 knowledge_base.default_page_size > 20。

    这个配置项以前没人读，改它不会生效；现在接上，默认值仍是原来的 20。
    """
    if default is None:
        try:
            from utils.config import load_config
            default = int(((load_config() or {}).get('knowledge_base') or {})
                          .get('default_page_size') or 20)
        except (TypeError, ValueError, Exception):  # noqa: BLE001 - 配置读不到就用默认
            default = 20
    try:
        n = int(request.args.get('limit', default))
    except (TypeError, ValueError):
        n = default
    return max(1, min(n, cap))


@app.route("/api/knowledge_base/status", methods=["GET"])
def knowledge_base_status():
    """知识库状态与 facet 概览（记录数/核心数/主题分布/四模块与九指标覆盖）。"""
    try:
        from analyzer.knowledge_base import get_knowledge_base
        return jsonify(success=True, data=get_knowledge_base().status())
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500


@app.route("/api/knowledge_base/search", methods=["GET"])
def knowledge_base_search():
    """文献检索：q + facet 过滤（topic/category/subcategory/module/indicator/min_relevance/core_only/year）。"""
    try:
        from analyzer.knowledge_base import get_knowledge_base
        kbmod = get_knowledge_base()
        core_only = str(request.args.get('core_only', '')).lower() in ('1', 'true', 'yes')
        result = kbmod.search(
            query=request.args.get('q', ''),
            topics=request.args.getlist('topic') or None,
            category=request.args.get('category') or None,
            subcategory=request.args.get('subcategory') or None,
            module=request.args.get('module') or None,
            indicator=request.args.get('indicator') or None,
            min_relevance=request.args.get('min_relevance') or None,
            core_only=core_only,
            year_from=request.args.get('year_from', type=int),
            year_to=request.args.get('year_to', type=int),
            limit=_kb_limit(),
        )
        result['kb_status'] = kbmod.index.get('status', 'ok')
        return jsonify(success=True, data=result)
    except ValueError as e:
        return jsonify(success=False, error=str(e)), 400
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500


@app.route("/api/knowledge_base/relevant", methods=["GET"])
def knowledge_base_relevant():
    """按模块/指标/主题召回支撑文献（把文科文献接到智能计算四模块与九指标）。"""
    try:
        from analyzer.knowledge_base import get_knowledge_base
        result = get_knowledge_base().relevant_literature(
            module=request.args.get('module') or None,
            indicator=request.args.get('indicator') or None,
            topic=request.args.get('topic') or None,
            limit=_kb_limit(10, 100),
            min_relevance=request.args.get('min_relevance') or '相关',
        )
        return jsonify(success=True, data=result)
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500


@app.route("/api/knowledge_base/record/<record_id>", methods=["GET"])
def knowledge_base_record(record_id):
    """按 id 取单篇完整题录（含摘要与判断理由）。"""
    try:
        from analyzer.knowledge_base import get_knowledge_base
        rec = get_knowledge_base().get_record(record_id)
        if rec is None:
            return jsonify(success=False, error=f'未找到文献 {record_id}'), 404
        return jsonify(success=True, data=rec)
    except Exception as e:
        return jsonify(success=False, error=str(e)), 500


# ============================================================
# 启动入口
# ============================================================

if __name__ == "__main__":
    cfg = load_config()
    flask_cfg = get_flask_config()

    print("=" * 60)
    print("  缅甸地缘风险智能分析原型系统")
    print(f"  启动地址: http://{flask_cfg.get('host', '0.0.0.0')}:{flask_cfg.get('port', 5000)}")
    print("=" * 60)

    # debug 模式仅在 reloader 子进程启动；非 debug 模式直接启动。
    embedded_scheduler = os.environ.get("ENABLE_EMBEDDED_SCHEDULER", "false").lower() == "true"
    if embedded_scheduler:
        if os.environ.get("APP_SHARED_MODE", "false").lower() == "true":
            raise RuntimeError("共享部署仅允许独立 worker 调度")
        if not flask_cfg.get("debug", False) or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
            _start_scheduler()

    # 启动即尝试采集一轮（仅爬取，不含 GDELT/分析）；可用 scheduler.boot_crawl: false 关闭
    boot_crawl = (cfg.get('scheduler') or {}).get('boot_crawl', True)
    if os.environ.get("BOOT_CRAWL", "").strip():
        boot_crawl = os.environ["BOOT_CRAWL"].strip().lower() == "true"
    if boot_crawl and not embedded_scheduler:
        if not flask_cfg.get("debug", False) or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
            _start_boot_crawl()

    # 遥感页首屏预热（后台线程，失败只记日志）
    if not flask_cfg.get("debug", False) or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from visualization.viirs_renderer import warm_up as _viirs_warm_up
        _viirs_warm_up()

    app.run(
        host=flask_cfg.get("host", "127.0.0.1"),
        port=flask_cfg.get("port", 5000),
        debug=flask_cfg.get("debug", False)
    )
