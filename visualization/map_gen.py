"""
visualization.map_gen - Folium 地图生成（浅色「晨雾」主题）

两类地图：
1. 省级风险分级填色图（choropleth）：GADM L1 真实省界按风险分染色，
   连续色阶 6 档，悬停/点击查看详情
2. 事件密度（KDE）地图：真实国界/省界 + 加权核密度热力面

性能设计：GADM 边界经 Douglas-Peucker 简化并缓存，
渲染用 HTML 体积约为原始 GeoJSON 的 1/5，显著加快前端加载。
"""
import copy
import os
import re
from html import escape
from utils.data_contract import finite_number
import math
import base64
import threading
import logging
import folium
import numpy as np
from folium.plugins import HeatMap
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# 缅甸主要省份及其大致经纬度（历史兼容，app.py 引用）
MYANMAR_PROVINCES = {
    "仰光省": (16.87, 96.20),
    "曼德勒省": (21.97, 96.08),
    "内比都": (19.76, 96.07),
    "掸邦": (21.50, 98.00),
    "克钦邦": (25.00, 97.50),
    "克伦邦": (17.00, 97.75),
    "钦邦": (21.50, 93.50),
    "克耶邦": (19.50, 97.50),
    "孟邦": (16.30, 97.70),
    "若开邦": (20.50, 93.20),
    "勃固省": (18.00, 96.50),
    "马圭省": (20.00, 95.00),
    "实皆省": (23.50, 95.00),
    "德林达依省": (12.25, 99.00),
    "伊洛瓦底省": (15.50, 95.50),
}

# 缅甸中心点（用于初始化地图）
MYANMAR_CENTER = (19.76, 96.07)

# ============================================================
# 风险色阶：连续渐变（6 档语义分级，颜色本身连续插值）
# 柔和的鼠尾草绿 → 杏黄 → 珊瑚 → 浆果红，在浅色底图上清爽且可辨
# ============================================================
_RISK_STOPS = [
    (0.00, (110, 190, 152)),   # 低风险 鼠尾草绿
    (0.20, (168, 208, 122)),   # 中低 嫩芽绿
    (0.40, (240, 207, 110)),   # 中等 杏黄
    (0.55, (238, 168, 96)),    # 中高 暖橙
    (0.70, (229, 124, 96)),    # 高 珊瑚
    (0.85, (212, 86, 100)),    # 高风险 浆果红
    (1.00, (158, 48, 86)),     # 极高 深莓
]

# 地图内浮层统一采用「精密仪表」风格（白底、发丝线、小圆角），与系统页面 tech.css 一致
_UI_FONT = "font-family:'Bahnschrift','HarmonyOS Sans SC','Microsoft YaHei UI','PingFang SC','Microsoft YaHei',sans-serif;"
_TOOLTIP_CSS = ("background:rgba(255,255,255,0.97);color:#0f1f2e;border:1px solid #b6c4d0;border-left:2px solid #0e86b3;"
                "border-radius:4px;box-shadow:0 10px 24px -12px rgba(15,31,46,0.4);" + _UI_FONT)
_POPUP_CSS = "background:#ffffff;color:#0f1f2e;border-radius:4px;" + _UI_FONT
_PANEL_CSS = ("background:rgba(255,255,255,0.94);color:#44576a;border:1px solid #d8e0e7;"
              "box-shadow:0 12px 28px -16px rgba(15,31,46,0.45);border-radius:4px;" + _UI_FONT)
_KDE_COLORS = ["#9ccbe8", "#f3cf7a", "#ee9466", "#d4526a"]
_GLOW_GRADIENT = {0.2: "#8fd0b0", 0.5: "#f2d36b", 0.8: "#ee9a6a", 1.0: "#d9586a"}
_NO_DATA_FILL = "#cfd9d6"
_HIGHLIGHT = "#2b7a70"

# 图例分级（展示用）
_LEGEND_LEVELS = [
    ("低风险", 0.0), ("中低", 0.25), ("中等", 0.45),
    ("中高", 0.6), ("高", 0.75), ("极高", 0.95),
]

# 简化后边界缓存 {level: geojson_dict}
_SIMPLIFIED_CACHE: Dict[int, dict] = {}
_SIMPLIFY_EPSILON = 0.008  # 约 0.9km，国界渲染足够

# ============================================================
# CDN → 本地静态文件映射（消除外部依赖，避免 Edge Tracking Prevention 拦截）
# Folium 生成的 HTML 内含 10+ 个 CDN 引用（Leaflet/jQuery/Bootstrap/FA 等），
# 统一替换为 static/vendor/ 下的本地副本。
# ============================================================
_CDN_TO_LOCAL: Dict[str, str] = {
    "https://cdn.jsdelivr.net/npm/leaflet@1.9.3/dist/leaflet.css":
        "/static/vendor/leaflet/leaflet.css",
    "https://cdn.jsdelivr.net/npm/leaflet@1.9.3/dist/leaflet.js":
        "/static/vendor/leaflet/leaflet.js",
    "https://code.jquery.com/jquery-3.7.1.min.js":
        "/static/vendor/jquery/jquery-3.7.1.min.js",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.2.2/dist/css/bootstrap.min.css":
        "/static/vendor/bootstrap/bootstrap.min.css",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.2.2/dist/js/bootstrap.bundle.min.js":
        "/static/vendor/bootstrap/bootstrap.bundle.min.js",
    "https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free@6.2.0/css/all.min.css":
        "/static/vendor/fontawesome/all.min.css",
    "https://cdnjs.cloudflare.com/ajax/libs/Leaflet.awesome-markers/2.0.2/leaflet.awesome-markers.css":
        "/static/vendor/awesome-markers/leaflet.awesome-markers.css",
    "https://cdnjs.cloudflare.com/ajax/libs/Leaflet.awesome-markers/2.0.2/leaflet.awesome-markers.js":
        "/static/vendor/awesome-markers/leaflet.awesome-markers.js",
    "https://cdn.jsdelivr.net/gh/python-visualization/folium/folium/templates/leaflet.awesome.rotate.min.css":
        "/static/vendor/awesome-markers/leaflet.awesome.rotate.min.css",
    "https://netdna.bootstrapcdn.com/bootstrap/3.0.0/css/bootstrap-glyphicons.css":
        "/static/vendor/bootstrap/bootstrap-glyphicons.css",
    "https://cdn.jsdelivr.net/gh/python-visualization/folium@main/folium/templates/leaflet_heat.min.js":
        "/static/vendor/leaflet/leaflet_heat.min.js",
}


def _localize_cdn(html: str) -> str:
    """将 Folium 生成的 HTML 中的 CDN URL 替换为本地静态文件路径；
    并移除 Folium 面向 Jupyter 的“信任笔记本”提示（生产页面不应出现）。"""
    for cdn_url, local_path in _CDN_TO_LOCAL.items():
        html = html.replace(cdn_url, local_path)
    html = re.sub(
        r'<div[^>]*>\s*Make this Notebook Trusted to load map[^<]*</div>',
        '', html, flags=re.IGNORECASE | re.DOTALL)
    html = re.sub(r'Make this Notebook Trusted to load map[^<]*', '', html)
    return html


# ============================================================
# 底图容错：天地图 TK 优先 + Esri/OSM 双通道兜底 + Leaflet 韧性选项
# ============================================================
# 天地图 WMTS（tk 从环境变量 TDT_TK 读取，浏览器端 key，防护靠域名白名单）
# 矢量底图 vec_w + 矢量注记 cva_w，EPSG:3857；子域名 t0~t7
_TDT_SUBDOMAINS = "01234567"
_TDT_ATTR = "\u00a9 \u5929\u5730\u56fe"

# Esri Light Gray Canvas（无需密钥，境内直连可达，作为天地图不可用时的兜底）
_ESRI_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
    "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
)
_ESRI_ATTR = "Tiles \u00a9 Esri \u2014 Esri, HERE, Garmin, \u00a9 OpenStreetMap contributors"
# 兜底源：OpenStreetMap（不同供应商，海外/云端可达）
_OSM_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
_OSM_ATTR = "\u00a9 OpenStreetMap contributors"
# 双通道均失败时的本地浅色占位瓦
_TILE_ERROR_URL = "/static/images/tile-fallback-light.png"
# 透明 1x1 PNG（用于 errorTileUrl，不遮挡已加载底图）
_TRANSPARENT_1PX = (
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgYGBg"
    "AAAABQABpfZFQAAAAABJRU5ErkJggg=="
)


def _tianditu_url(layer: str, tk: str) -> str:
    """
    拼接天地图 WMTS 瓦片地址。

    {s}/{x}/{y}/{z} 留给 Leaflet 运行时替换（{s} 须配合 subdomains=_TDT_SUBDOMAINS），
    注意 TILEROW={y}、TILECOL={x}，不能写反。

    :param layer: 'vec' 矢量底图 或 'cva' 矢量注记
    :param tk:    天地图浏览器端 tk
    :return:      可直接传给 folium.TileLayer(tiles=...) 的 URL 模板
    """
    url_type = "vec_w" if layer == "vec" else "cva_w"
    return (
        f"https://t{{s}}.tianditu.gov.cn/{url_type}/wmts?SERVICE=WMTS&REQUEST=GetTile"
        f"&VERSION=1.0.0&LAYER={layer}&STYLE=default&TILEMATRIXSET=w&FORMAT=tiles"
        f"&TILEMATRIX={{z}}&TILEROW={{y}}&TILECOL={{x}}&tk={tk}"
    )


def _add_basemap(m: folium.Map) -> None:
    """
    为地图添加容错底图：天地图 TK 可用时优先使用天地图矢量底图+注记，
    Esri 浅灰作兜底；TK 不可用时保持 Esri 主通道 + OSM 备用通道。

    三项 Leaflet 韧性选项修复"放大缩小出现大量空白板块"：
      - updateWhenZooming=False: 缩放动画期间不清空瓦片网格，
        已加载瓦片临时拉伸显示，动画结束再按需请求新级别
      - updateWhenIdle=True: 连续拖拽停止后才批量加载，
        避免中间位置瓦片请求挤占带宽
      - keepBuffer=6: 屏幕外保留 6 圈瓦片缓存（默认 2），
        缩小后再放大立即回填，无需等待网络

    降级链（有 TK）：天地图主底图失败 → Esri 兜底层 →
    两者均失败 → 透明占位瓦 + 本地边界照常显示。
    降级链（无 TK）：Esri 主底图失败 → OSM 兜底层 →
    两者均失败 → 同上。

    兜底层默认不挂到地图上：境内访问对应瓦片服务器可能超时，
    无条件预加载会在控制台刷出 ERR_CONNECTION_TIMED_OUT。
    """
    tdt_tk = os.environ.get("TDT_TK", "").strip()

    # 基础缩放控件保持可触达尺寸，地图数据图形不改变原有映射。
    m.get_root().header.add_child(folium.Element(
        '<style>.leaflet-control-zoom a{width:44px!important;height:44px!important;line-height:44px!important}'
        '.leaflet-container a.leaflet-popup-close-button{width:44px;height:44px;line-height:44px}</style>'))

    if tdt_tk:
        # ── 天地图主底图：矢量底图 vec_w + 矢量注记 cva_w ──
        # 注记层在底图之上，control=False 不显示在图层面板
        # zIndex=3：主底图失败挂上 Esri 兜底层时，注记仍压在最上方
        folium.TileLayer(
            tiles=_tianditu_url("cva", tdt_tk), attr=_TDT_ATTR, subdomains=_TDT_SUBDOMAINS,
            max_zoom=18, control=False, name="天地图注记", zIndex=3,
            keepBuffer=6, updateWhenZooming=False, updateWhenIdle=True,
            errorTileUrl=_TRANSPARENT_1PX,
        ).add_to(m)
        primary = folium.TileLayer(
            tiles=_tianditu_url("vec", tdt_tk), attr=_TDT_ATTR, subdomains=_TDT_SUBDOMAINS,
            max_zoom=18, control=False, name="天地图矢量底图", zIndex=2,
            keepBuffer=6, updateWhenZooming=False, updateWhenIdle=True,
            errorTileUrl=_TRANSPARENT_1PX,
        ).add_to(m)
        # Esri 兜底通道（垫底，不进图层控制面板）
        fallback = folium.TileLayer(
            tiles=_ESRI_URL, attr=_ESRI_ATTR,
            max_zoom=20, max_native_zoom=16, control=False, show=False,
            updateWhenIdle=True, updateWhenZooming=False, keepBuffer=4,
            errorTileUrl=_TILE_ERROR_URL,
        ).add_to(m)
    else:
        # ── 无 TK：保持原 Esri 主通道 + OSM 备用通道 ──
        # 兜底通道（垫底，不进图层控制面板）
        fallback = folium.TileLayer(
            tiles=_OSM_URL, attr=_OSM_ATTR,
            max_zoom=20, max_native_zoom=19, control=False, show=False,
            updateWhenIdle=True, updateWhenZooming=False, keepBuffer=4,
            errorTileUrl=_TILE_ERROR_URL,
        ).add_to(m)
        # 主浅色底图（不透明瓦片，正常加载时完全覆盖兜底层）
        primary = folium.TileLayer(
            tiles=_ESRI_URL, attr=_ESRI_ATTR,
            max_zoom=20, max_native_zoom=16, control=False,
            keepBuffer=6, updateWhenZooming=False, updateWhenIdle=True,
            errorTileUrl=_TRANSPARENT_1PX,
        ).add_to(m)

    from branca.element import MacroElement, Template
    status = MacroElement()
    status._template = Template("""
        {% macro script(this, kwargs) %}
        (function () {
            var map = {{this._parent.get_name()}};
            var control = L.control({position: 'bottomleft'});
            var box;
            control.onAdd = function () {
                box = L.DomUtil.create('div', 'basemap-status');
                box.style.cssText = 'background:rgba(255,255,255,0.94);color:#44576a;padding:5px 10px;font-size:12px;border-radius:4px;border:1px solid #d8e0e7;border-left:2px solid #0e86b3;margin-bottom:28px;font-family:Bahnschrift,"Microsoft YaHei UI",sans-serif;letter-spacing:.02em;';
                box.textContent = '底图加载中；分析图层不依赖底图成功';
                return box;
            };
            control.addTo(map);
            var fallbackLayer = {{this.fallback}};
            // 兜底层默认不加载，避免境内超时在控制台刷错误
            map.removeLayer(fallbackLayer);
            var fallbackOn = false;
            function enableFallback() {
                if (fallbackOn) return;
                fallbackOn = true;
                map.addLayer(fallbackLayer);
                bind(fallbackLayer, 'fallback');
            }
            var failed = {primary: false, fallback: false};
            // 只在主底图失败时提示；兜底源单独失败不影响显示。
            function render() {
                box.textContent = !failed.primary ? '底图已加载{{this.source_label}}'
                    : failed.fallback ? '底图不可用：仍显示本地边界和分析图层'
                    : '主底图部分失败，正在显示备用底图';
            }
            function bind(layer, name) {
                layer.on('loading', function () { failed[name] = false; });
                layer.on('tileerror', function () {
                    failed[name] = true;
                    if (name === 'primary') { enableFallback(); render(); }
                    else if (failed.primary) { render(); }
                });
                layer.on('load', function () {
                    if (name === 'primary' || failed.primary) render();
                });
            }
            bind({{this.primary}}, 'primary');
        })();
        {% endmacro %}
    """)
    status.primary = primary.get_name()
    status.fallback = fallback.get_name()
    status.source_label = "（天地图）" if tdt_tk else ""
    m.add_child(status)


def risk_color_continuous(score_norm: float) -> str:
    """归一化风险分(0~1) → 连续插值色（hex）"""
    s = max(0.0, min(1.0, float(score_norm)))
    for i in range(len(_RISK_STOPS) - 1):
        p0, c0 = _RISK_STOPS[i]
        p1, c1 = _RISK_STOPS[i + 1]
        if s <= p1:
            t = (s - p0) / (p1 - p0) if p1 > p0 else 0.0
            rgb = [int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3)]
            return "#{:02x}{:02x}{:02x}".format(*rgb)
    return "#{:02x}{:02x}{:02x}".format(*_RISK_STOPS[-1][1])


def risk_level_name(score_norm: float) -> str:
    """归一化风险分 → 6 档文字等级"""
    if score_norm >= 0.85:
        return "极高风险"
    if score_norm >= 0.70:
        return "高风险"
    if score_norm >= 0.55:
        return "中高风险"
    if score_norm >= 0.40:
        return "中等风险"
    if score_norm >= 0.20:
        return "中低风险"
    return "低风险"


# ============================================================
# 边界简化（Douglas-Peucker，迭代实现避免深递归）
# ============================================================

def _dp_simplify(points: List, epsilon: float) -> List:
    """对单个环做 Douglas-Peucker 简化（保留首尾点）"""
    n = len(points)
    if n < 5:
        return points
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    eps2 = epsilon * epsilon
    while stack:
        s, e = stack.pop()
        if e <= s + 1:
            continue
        ax, ay = points[s]
        bx, by = points[e]
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy
        max_d, idx = -1.0, -1
        for i in range(s + 1, e):
            px, py = points[i]
            if seg2 == 0:
                d2 = (px - ax) ** 2 + (py - ay) ** 2
            else:
                t = ((px - ax) * dx + (py - ay) * dy) / seg2
                t = max(0.0, min(1.0, t))
                d2 = (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2
            if d2 > max_d:
                max_d, idx = d2, i
        if max_d > eps2:
            keep[idx] = True
            stack.append((s, idx))
            stack.append((idx, e))
    return [p for p, k in zip(points, keep) if k]


def _simplify_geojson(gj: dict, epsilon: float) -> dict:
    """简化 FeatureCollection 内所有多边形环，坐标保留 4 位小数"""
    out_features = []
    for feat in gj.get("features", []):
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates")
        new_coords = None
        if gtype == "Polygon" and coords:
            rings = [_dp_simplify(r, epsilon) for r in coords]
            rings = [r for r in rings if len(r) >= 4]
            if rings:
                new_coords = [[[round(x, 4) for x in pt] for pt in r]
                              for r in rings]
        elif gtype == "MultiPolygon" and coords:
            polys = []
            for poly in coords:
                rings = [_dp_simplify(r, epsilon) for r in poly]
                rings = [r for r in rings if len(r) >= 4]
                if rings:
                    polys.append([[[round(x, 4) for x in pt] for pt in r]
                                  for r in rings])
            if polys:
                new_coords = polys
        if new_coords is None:
            continue
        out_features.append({
            "type": "Feature",
            "properties": feat.get("properties", {}),
            "geometry": {"type": gtype, "coordinates": new_coords},
        })
    return {"type": "FeatureCollection", "features": out_features}


def _simplified_boundaries(level: int) -> dict:
    """加载并缓存简化后的 GADM 边界（渲染专用，勿用于空间统计）"""
    if level not in _SIMPLIFIED_CACHE:
        from data.admin_boundaries import load_boundaries
        raw = load_boundaries(level)
        _SIMPLIFIED_CACHE[level] = _simplify_geojson(raw, _SIMPLIFY_EPSILON)
        logger.info(
            f"[MapGen] 边界简化 L{level}: "
            f"{len(_SIMPLIFIED_CACHE[level]['features'])} features"
        )
    return _SIMPLIFIED_CACHE[level]


def _legend_html() -> str:
    """风险色阶图例（固定渐变条 + 6 档标签）"""
    stops = ", ".join(
        f"rgb({c[0]},{c[1]},{c[2]}) {int(p * 100)}%"
        for p, c in _RISK_STOPS
    )
    labels = "".join(
        f'<span style="flex:1;text-align:center">{name}</span>'
        for name, _ in _LEGEND_LEVELS
    )
    return (
        '<div class="risk-map-legend" style="position:fixed;bottom:12px;right:12px;z-index:999;'
        'padding:10px 14px;font-size:11px;width:250px;' + _PANEL_CSS + '">'
        '<div style="margin-bottom:6px;font-weight:600;color:#24333b">风险等级色阶 (0-100)</div>'
        f'<div style="height:8px;border-radius:8px;'
        f'background:linear-gradient(to right,{stops})"></div>'
        f'<div style="display:flex;margin-top:4px">{labels}</div>'
        '</div>'
    )


def _source_note_html(text: str) -> str:
    """左下角数据来源说明栏；左边距避开宽 238px 的 KDE 图例，不遮挡其刻度文字"""
    return (
        '<div style="position:fixed;bottom:12px;left:262px;z-index:999;'
        'padding:6px 12px;font-size:11px;' + _PANEL_CSS + '">' + text + '</div>'
    )


def _kde_legend_html(density=None) -> str:
    """报道事件密度色标图例（左下角）；标题显式标注报道驱动，避免误读为实际冲突密度"""
    return (
        '<div class="kde-map-legend" style="position:fixed;bottom:12px;left:12px;z-index:999;'
        'padding:10px 14px;font-size:11px;width:238px;' + _PANEL_CSS + '">'
        '<div style="margin-bottom:4px;font-weight:600;color:#24333b">报道事件密度 (GDELT KDE)</div>'
        '<div style="color:#5b6b73;line-height:1.45;margin-bottom:4px">'
        '事件需被媒体报道才会进入；热区反映报道关注度，不等于实际冲突密度</div>'
        f'<div>共享带宽 {(density or {}).get("bandwidth_km", "--")} km；'
        f'色标上限 {(density or {}).get("color_max_per_km2_day", "--")} /km²/天（以上饱和）</div>'
        '<div style="height:8px;margin-top:4px;border-radius:8px;background:'
        f'linear-gradient(to right,{",".join(_KDE_COLORS)})"></div>'
        '<div style="display:flex;margin-top:3px">'
        '<span style="flex:1">低</span>'
        '<span style="flex:1;text-align:center">中</span>'
        '<span style="flex:1;text-align:right">高</span>'
        '</div></div>'
    )


def render_density_png(z, bbox) -> str:
    """
    将密度矩阵渲染为 PNG（base64 data URI），供 folium ImageOverlay 叠加

    栅格渲染替代点式热力：任意缩放均平滑连续，无圆点伪影。
    低密度区（≤0.02）设为全透明，不遮盖底图。

    :param z: 归一化密度矩阵 (rows×cols，境外为 0)
    :param bbox: [[lat_min, lon_min], [lat_max, lon_max]]
    :return: data:image/png;base64,... 字符串
    """
    import io as _io
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    rows, cols = z.shape
    cmap = LinearSegmentedColormap.from_list("kde", _KDE_COLORS)
    cmap.set_bad(alpha=0)  # 掩膜区域透明
    zm = np.ma.masked_where(z <= 0.02, z)

    fig = plt.figure(figsize=(cols / 25.0, rows / 25.0), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.imshow(
        zm, origin="lower", cmap=cmap,
        extent=[bbox[0][1], bbox[1][1], bbox[0][0], bbox[1][0]],
        interpolation="bilinear",
    )
    buf = _io.BytesIO()
    fig.savefig(buf, format="png", transparent=True)
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(
        buf.getvalue()).decode("ascii")


class RiskMapGenerator:
    """风险地图生成器（分级填色 + 事件密度）"""

    # ============================================================
    # 1. 省级风险分级填色图（choropleth）
    # ============================================================

    def generate_heatmap(self, risk_data: List[Dict]) -> str:
        """
        生成省级风险分级填色地图：GADM L1 省界按风险分连续染色

        :param risk_data: [{province, risk_score, risk_level}, ...]
        :return: HTML 字符串
        """
        from data.admin_boundaries import PROVINCE_EN2CN
        from folium.features import GeoJsonPopup, GeoJsonTooltip

        m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
        _add_basemap(m)

        risk_data = [item for item in risk_data if finite_number(item.get('risk_score'))]
        by_prov = {item.get("province", ""): item for item in risk_data}
        gj = copy.deepcopy(_simplified_boundaries(1))

        # 注入展示属性（中文名/分值文本），供 tooltip 与 popup 使用
        for feat in gj["features"]:
            name_en = feat["properties"].get("NAME_1", "")
            name_cn = PROVINCE_EN2CN.get(name_en, name_en)
            item = by_prov.get(name_cn)
            feat["properties"]["name_cn"] = name_cn
            if item:
                norm = self._normalize_score(item.get("risk_score", 50))
                feat["properties"]["score_text"] = (
                    self._score_text(item)
                )
            else:
                feat["properties"]["score_text"] = "暂无数据"

        def style_fn(f):
            name_cn = f["properties"].get("name_cn", "")
            item = by_prov.get(name_cn)
            if item:
                norm = self._normalize_score(item.get("risk_score", 50))
                return {
                    "color": "#ffffff",
                    "weight": 0.8,
                    "fillColor": risk_color_continuous(norm),
                    "fillOpacity": 0.62,
                }
            return {
                "color": "#ffffff", "weight": 0.8,
                "fillColor": _NO_DATA_FILL, "fillOpacity": 0.25,
            }

        def highlight_fn(f):
            return {"weight": 2, "color": _HIGHLIGHT, "fillOpacity": 0.75}

        layer = folium.GeoJson(
            gj,
            name="省级风险",
            style_function=style_fn,
            highlight_function=highlight_fn,
            tooltip=GeoJsonTooltip(
                fields=["name_cn", "score_text"], labels=False,
                style=_TOOLTIP_CSS +
                      "pointer-events:none;"
            ),
        )
        GeoJsonPopup(
            fields=["name_cn", "score_text"],
            labels=False,   # labels=True 会把 name_cn/score_text 这类字段键当标签直接显示给用户
            style=_POPUP_CSS +
                  "font-size:13px;",
        ).add_to(layer)
        layer.add_to(m)

        # 国界描边（L0，覆盖在省界之上更清晰）
        folium.GeoJson(
            _simplified_boundaries(0),
            name="国界",
            style_function=lambda f: {
                "color": "#6f8a8f", "weight": 1.4, "fill": False,
            },
        ).add_to(m)

        folium.LayerControl(collapsed=False).add_to(m)
        m.get_root().html.add_child(folium.Element(_legend_html()))
        m.get_root().html.add_child(folium.Element(_source_note_html(
            "数据源详见各省样本；已定位事件规则烈度均值（非全国风险/概率）· GADM 4.1 · "
            "点击省份查看详情"
        )))
        return _localize_cdn(m._repr_html_())

    # ============================================================
    # 1b. 省级风险混合图（风险圆点 + 省界描边，悬停/点击高亮）
    # ============================================================

    def generate_risk_hybrid_map(self, risk_data: List[Dict]) -> str:
        """
        生成混合风格风险地图：经典风险圆点 + GADM 真实省界描边

        兼顾小组讨论中两种偏好：圆点直观展示风险强度，
        省界提供行政区划认知；悬停/点击省份时边框高亮。

        :param risk_data: [{province, risk_score, risk_level}, ...]
        :return: HTML 字符串
        """
        from data.admin_boundaries import PROVINCE_EN2CN, province_centroids
        from folium.features import GeoJsonPopup, GeoJsonTooltip

        m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
        _add_basemap(m)

        risk_data = [item for item in risk_data if finite_number(item.get('risk_score'))]
        by_prov = {item.get("province", ""): item for item in risk_data}
        centroids = province_centroids()  # 真实几何质心，替代手写坐标
        # 预计算各省质心坐标（光晕/圆点共用）
        prov_points = {
            item.get("province", ""): (
                centroids.get(item.get("province", ""))
                or MYANMAR_PROVINCES.get(item.get("province", "")))
            for item in risk_data
        }

        # 荧光光晕层（热力图风格渐变荧光，垫于边界与圆点之下）
        heat_data = []
        for item in risk_data:
            pt = prov_points.get(item.get("province", ""))
            if pt:
                heat_data.append([
                    pt[0], pt[1],
                    self._normalize_score(item.get("risk_score", 50))])
        if heat_data:
            HeatMap(
                heat_data,
                name="风险光晕",
                radius=25,
                blur=22,
                max_zoom=10,
                gradient=_GLOW_GRADIENT,
            ).add_to(m)
            # 光晕 canvas 默认拦截指针事件，会遮蔽省界悬停高亮，禁用之
            m.get_root().header.add_child(folium.Element(
                "<style>.leaflet-overlay-pane canvas"
                "{pointer-events:none;}</style>"))

        gj = copy.deepcopy(_simplified_boundaries(1))

        # 注入展示属性（供 tooltip/popup/高亮取色）
        for feat in gj["features"]:
            name_en = feat["properties"].get("NAME_1", "")
            name_cn = PROVINCE_EN2CN.get(name_en, name_en)
            item = by_prov.get(name_cn)
            feat["properties"]["name_cn"] = name_cn
            if item:
                norm = self._normalize_score(item.get("risk_score", 50))
                feat["properties"]["score_text"] = (
                    self._score_text(item)
                )
                feat["properties"]["_risk_color"] = risk_color_continuous(norm)
            else:
                feat["properties"]["score_text"] = "暂无数据"
                feat["properties"]["_risk_color"] = _NO_DATA_FILL

        def style_fn(f):
            # 近透明填充：视觉上不可见，但让多边形内部参与鼠标命中，
            # 否则 fill:false 时仅 1px 边线可触发悬停高亮（闪烁根因）
            return {
                "color": "#8fa6a3", "weight": 1.1,
                "fill": True, "fillColor": "#000000", "fillOpacity": 0.01,
            }

        def highlight_fn(f):
            # 悬停/点击高亮：白色粗边框 + 本省风险色淡填色
            return {
                "weight": 2.6, "color": _HIGHLIGHT,
                "fill": True,
                "fillColor": f["properties"].get("_risk_color", _NO_DATA_FILL),
                "fillOpacity": 0.30,
            }

        layer = folium.GeoJson(
            gj,
            name="省界（悬停高亮）",
            style_function=style_fn,
            highlight_function=highlight_fn,
            tooltip=GeoJsonTooltip(
                fields=["name_cn", "score_text"], labels=False,
                # pointer-events:none 防止 tooltip 截获鼠标导致高亮闪烁
                style=_TOOLTIP_CSS +
                      "pointer-events:none;"
            ),
        )
        GeoJsonPopup(
            fields=["name_cn", "score_text"],
            labels=False,   # 字段键（name_cn/score_text）不应作为标签展示给用户
            style=_POPUP_CSS +
                  "font-size:13px;",
        ).add_to(layer)
        layer.add_to(m)

        # 风险圆点（位于真实几何质心，半径/颜色随风险分）
        for item in risk_data:
            province = item.get("province", "")
            risk_level = item.get("risk_level", "未知")
            score_norm = self._normalize_score(item.get("risk_score", 50))

            latlon = prov_points.get(province)
            if not latlon:
                continue
            color = risk_color_continuous(score_norm)
            trend_dir = "未计算（不能以分值高低推断趋势）"
            popup_html = (
                f"<div style='min-width:150px'>"
                f"<b style='font-size:14px'>{province}</b><br>"
                f"<hr style='border:1px solid #ddd;margin:4px 0'>"
                f"风险分: <b>{score_norm * 100:.1f}</b><br>"
                f"{self._score_text(item)}<br>"
                f"趋势: {trend_dir}<br>"
                f"<span style='font-size:11px;color:#666'>"
                f"经纬度: ({latlon[0]:.2f}, {latlon[1]:.2f})"
                f"</span></div>"
            )
            folium.CircleMarker(
                location=list(latlon),
                radius=6 + score_norm * 10,
                color=color,
                fill=True,
                fill_opacity=0.75,
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=f"{province}: {score_norm * 100:.1f}",
                # 禁止事件冒泡，避免干扰省界悬停高亮的稳定性
                bubbling_mouse_events=False,
            ).add_to(m)

        # 国界描边
        folium.GeoJson(
            _simplified_boundaries(0),
            name="国界",
            style_function=lambda f: {
                "color": "#6f8a8f", "weight": 1.4, "fill": False,
            },
        ).add_to(m)

        folium.LayerControl(collapsed=False).add_to(m)
        m.get_root().html.add_child(folium.Element(_legend_html()))
        m.get_root().html.add_child(folium.Element(_source_note_html(
            "数据源详见各省样本；已定位事件规则烈度均值（非全国风险/概率）· GADM 4.1 · "
            "悬停省份高亮，点击查看详情"
        )))
        return _localize_cdn(m._repr_html_())

    # ============================================================
    # 1c. 统一地图（自定义图层面板版：五图层可开关叠加）
    # ============================================================

    def generate_unified_map(self, risk_data: List[Dict],
                             density: Dict = None, days: int = 7,
                             compact: bool = False) -> str:
        """
        生成统一地图：单张地图内含全部可叠加图层，由前端自定义
        图层面板控制开关/互斥/透明度（替代多地图切换）。

        图层（自下而上）：
            choropleth 区域填色（与散点互斥，默认关）
            kde        事件密度栅格（可叠加，默认开）
            borders    省界交互层（悬停高亮/tooltip/弹窗）
            hybrid     风险散点+荧光光晕（与填色互斥，默认开）
            country    国界描边

        通过注入脚本将图层对象注册到 window._mmLayers，
        供前端面板控制；不使用 folium 原生 LayerControl。

        :param risk_data: 省级风险数据（可为空）
        :param density: KDE compute() 结果（可为 None 或降级态）
        :param days: 窗口天数（展示用）
        :return: HTML 字符串
        """
        if compact:
            return self.generate_home_map(risk_data)
        from data.admin_boundaries import PROVINCE_EN2CN, province_centroids
        from folium.features import GeoJsonPopup, GeoJsonTooltip

        m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
        _add_basemap(m)

        risk_data = [item for item in risk_data if finite_number(item.get('risk_score'))]
        by_prov = {item.get("province", ""): item for item in risk_data}
        centroids = province_centroids()
        prov_points = {
            item.get("province", ""): (
                centroids.get(item.get("province", ""))
                or MYANMAR_PROVINCES.get(item.get("province", "")))
            for item in risk_data
        }

        def _inject_props(gj):
            for feat in gj["features"]:
                name_en = feat["properties"].get("NAME_1", "")
                name_cn = PROVINCE_EN2CN.get(name_en, name_en)
                item = by_prov.get(name_cn)
                feat["properties"]["name_cn"] = name_cn
                if item:
                    norm = self._normalize_score(item.get("risk_score", 50))
                    feat["properties"]["score_text"] = (
                        f"{risk_level_name(norm)} · {norm * 100:.1f} 分")
                    feat["properties"]["_risk_color"] = (
                        risk_color_continuous(norm))
                    feat["properties"]["_risk_level"] = risk_level_name(norm)
                    feat["properties"]["_trend"] = "需等长前后期观测，当前未计算"
                else:
                    feat["properties"]["score_text"] = "暂无数据"
                    feat["properties"]["_risk_color"] = _NO_DATA_FILL
                    feat["properties"]["_risk_level"] = "--"
                    feat["properties"]["_trend"] = "--"

        # ---- 1) 区域填色层（默认关，与散点互斥）----
        gj_fill = copy.deepcopy(_simplified_boundaries(1))
        _inject_props(gj_fill)

        def fill_fn(f):
            name_cn = f["properties"].get("name_cn", "")
            item = by_prov.get(name_cn)
            if item:
                norm = self._normalize_score(item.get("risk_score", 50))
                return {
                    "color": "#ffffff", "weight": 0.8,
                    "fillColor": risk_color_continuous(norm),
                    "fillOpacity": 0.62,
                }
            return {
                "color": "#ffffff", "weight": 0.8,
                "fillColor": _NO_DATA_FILL, "fillOpacity": 0.25,
            }

        def fill_highlight_fn(f):
            """悬停/点击高亮：白色粗边框 + 填充透明度提升"""
            return {
                "weight": 2.6, "color": _HIGHLIGHT,
                "fillOpacity": 0.82,
            }

        # show=False：默认不上图（与散点互斥，由面板切换时才加载，
        # 避免面板绑定前短暂出现填色+散点同屏）
        choro_layer = folium.GeoJson(
            gj_fill, name="区域填色", style_function=fill_fn,
            highlight_function=fill_highlight_fn,
            tooltip=GeoJsonTooltip(
                fields=["name_cn", "score_text"], labels=False,
                style=_TOOLTIP_CSS +
                      "pointer-events:none;"
            ),
            show=False)
        GeoJsonPopup(
            fields=["name_cn", "score_text", "_risk_level", "_trend"],
            labels=False,   # 避免把 _risk_level/_trend 这类内部字段名当标签显示
            style=_POPUP_CSS +
                  "font-size:13px;",
        ).add_to(choro_layer)

        # ---- 2) 事件密度栅格层（可叠加；默认不上图，由面板开启）----
        kde_layer = None
        if (density and not density.get("degraded")
                and density.get("z_matrix") is not None):
            data_uri = render_density_png(
                density.get("comparable_z_matrix", density["z_matrix"]), density["bbox"])
            kde_layer = folium.raster_layers.ImageOverlay(
                image=data_uri,
                bounds=density["bbox"],
                name="事件密度 (KDE)",
                opacity=0.60,
                interactive=False,
            )

        # ---- 3) 混合层：荧光光晕 + 风险散点（默认开，与填色互斥）----
        hybrid_group = folium.FeatureGroup(name="风险散点")
        # 省质心散点不再叠加仿密度光晕；科学KDE由用户显式开启。

        for item in risk_data:
            province = item.get("province", "")
            risk_level = item.get("risk_level", "未知")
            score_norm = self._normalize_score(item.get("risk_score", 50))
            latlon = prov_points.get(province)
            if not latlon:
                continue
            color = risk_color_continuous(score_norm)
            trend_dir = "未计算（不能以分值高低推断趋势）"
            popup_html = (
                f"<div style='min-width:150px'>"
                f"<b style='font-size:14px'>{province}</b><br>"
                f"<hr style='border:1px solid #ddd;margin:4px 0'>"
                f"风险分: <b>{score_norm * 100:.1f}</b><br>"
                f"{self._score_text(item)}<br>"
                f"趋势: {trend_dir}<br>"
                f"<span style='font-size:11px;color:#666'>"
                f"经纬度: ({latlon[0]:.2f}, {latlon[1]:.2f})"
                f"</span></div>"
            )
            folium.CircleMarker(
                location=list(latlon),
                radius=6 + score_norm * 10,
                color=color,
                fill=True,
                fill_opacity=0.75,
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=f"{province}: {score_norm * 100:.1f}",
                bubbling_mouse_events=False,
            ).add_to(hybrid_group)

        # ---- 4) 省界交互层（悬停高亮 + tooltip + 弹窗）----
        gj_line = copy.deepcopy(_simplified_boundaries(1))
        _inject_props(gj_line)

        def line_fn(f):
            return {
                "color": "#8fa6a3", "weight": 1.1,
                "fill": True, "fillColor": "#000000",
                "fillOpacity": 0.01,
            }

        def line_highlight_fn(f):
            return {
                "weight": 2.6, "color": _HIGHLIGHT,
                "fill": True,
                "fillColor": f["properties"].get("_risk_color", _NO_DATA_FILL),
                "fillOpacity": 0.30,
            }

        borders_layer = folium.GeoJson(
            gj_line,
            name="省界",
            style_function=line_fn,
            highlight_function=line_highlight_fn,
            tooltip=GeoJsonTooltip(
                fields=["name_cn", "score_text"], labels=False,
                style=_TOOLTIP_CSS +
                      "pointer-events:none;"
            ),
        )
        GeoJsonPopup(
            fields=["name_cn", "score_text"],
            labels=False,   # 字段键（name_cn/score_text）不应作为标签展示给用户
            style=_POPUP_CSS +
                  "font-size:13px;",
        ).add_to(borders_layer)

        # ---- 5) 国界描边 ----
        country_layer = folium.GeoJson(
            _simplified_boundaries(0),
            name="国界",
            style_function=lambda f: {
                "color": "#6f8a8f", "weight": 1.4, "fill": False,
            },
        )

        # 叠加顺序（自下而上）：填色 → KDE → 省界 → 散点光晕 → 国界
        choro_layer.add_to(m)
        if kde_layer is not None:
            kde_layer.add_to(m)
        borders_layer.add_to(m)
        hybrid_group.add_to(m)
        country_layer.add_to(m)

        # 光晕 canvas 不拦截指针事件（保护省界悬停高亮）
        m.get_root().header.add_child(folium.Element(
            "<style>.leaflet-overlay-pane canvas"
            "{pointer-events:none;}</style>"))

        # 省界层 pointer-events:none：纯视觉，使鼠标事件穿透至下层填色区域
        # （区域填色模式下，填充区域需要直接响应悬停/点击）
        m.get_root().header.add_child(folium.Element(
            "<style>"
            f"#{borders_layer.get_name()} {{pointer-events:none;}}"
            f"#{borders_layer.get_name()} path {{pointer-events:none;}}"
            "</style>"))

        # 图例（保留可视化辅助；底部文字说明已移除，保持页面干净）
        m.get_root().html.add_child(folium.Element(_legend_html()))
        if kde_layer is not None:
            m.get_root().html.add_child(folium.Element(_kde_legend_html(density)))

        # 图层注册表：供前端自定义面板控制。
        # 注意：① script 段的子元素已处在外层 <script> 块内，
        # 绝不能再包 <script> 标签（嵌套会提前闭合外层块）；
        # ② setTimeout(0) 延迟到当前脚本块执行完毕后再注册，
        # 确保地图与图层变量均已定义；③ _repr_html_ 包进 iframe(srcdoc)，
        # 需同时注册到父窗口供外层面板读取（同源可访问）。
        kde_js = kde_layer.get_name() if kde_layer is not None else "null"
        # KDE 默认不上图（避免初始重叠遮挡），由面板勾选开启
        kde_default_off = (
            f"try{{{m.get_name()}.removeLayer({kde_js});}}catch(e){{}}"
            if kde_layer is not None else "")
        reg_script = (
            "setTimeout(function(){"
            + kde_default_off +
            "function _reg(t){"
            f"t._mmMap = {m.get_name()};"
            "t._mmLayers = {"
            f"choropleth: {choro_layer.get_name()},"
            f"hybrid: {hybrid_group.get_name()},"
            f"kde: {kde_js},"
            f"borders: {borders_layer.get_name()},"
            f"country: {country_layer.get_name()}"
            "};}"
            "_reg(window);"
            "function syncLegends(){"
            "var m=window._mmMap,l=window._mmLayers;"
            "var r=document.querySelector('.risk-map-legend'),k=document.querySelector('.kde-map-legend');"
            "if(r)r.style.display=m.hasLayer(l.hybrid)||m.hasLayer(l.choropleth)?'':'none';"
            "if(k)k.style.display=l.kde&&m.hasLayer(l.kde)?'':'none';"
            "var status=document.querySelector('.basemap-status');"
            "if(status)status.style.marginBottom=k&&l.kde&&m.hasLayer(l.kde)?(k.offsetHeight+20)+'px':'28px';}"
            "window._mmMap.on('layeradd layerremove',syncLegends);syncLegends();"
            "if(window.parent && window.parent !== window){"
            "try{_reg(window.parent);}catch(e){}"
            "}"
            "}, 0);"
        )
        m.get_root().script.add_child(folium.Element(reg_script))

        return _localize_cdn(m._repr_html_())

    # ============================================================
    # 2. 默认地图（无数据时：灰色省界 + 提示）
    # ============================================================

    def generate_home_map(self, risk_data: List[Dict]) -> str:
        """首页仅保留省级填色与国界；不生成散点、KDE或复杂控制。"""
        from data.admin_boundaries import PROVINCE_EN2CN
        from html import escape
        m = folium.Map(location=MYANMAR_CENTER, zoom_start=4, tiles=None,
                       scroll_wheel_zoom=False, zoom_snap=0.25)
        _add_basemap(m)
        m.get_root().header.add_child(folium.Element(
            '<style>.leaflet-interactive:focus-visible{outline:3px solid #2b7a70;outline-offset:2px}</style>'))
        rows = {r.get('province'): r for r in risk_data if finite_number(r.get('risk_score'))}
        gj = copy.deepcopy(_simplified_boundaries(1))
        for feature in gj['features']:
            props = feature['properties']
            name = PROVINCE_EN2CN.get(props.get('NAME_1'), props.get('NAME_1', ''))
            row = rows.get(name)
            props['name_cn'] = escape(name)
            props['preview_text'] = '无有效观测'
            props['_preview_color'] = _NO_DATA_FILL
            if row:
                score = self._normalize_score(row['risk_score'])
                count = row.get('sample_count')
                sample = f'{count}条记录' if finite_number(count) else '样本数未提供'
                props['preview_text'] = f'规则烈度 {score * 100:.1f}分；{sample}'
                if finite_number(count) and count < 5:
                    props['preview_text'] += '（样本偏少，结论不稳）'
                props['_preview_color'] = risk_color_continuous(score)
        layer = folium.GeoJson(gj, name='首页省级规则烈度',
            style_function=lambda f: {'color':'#ffffff','weight':.8,
                'fillColor':f['properties']['_preview_color'],'fillOpacity':.65},
            highlight_function=lambda f: {'weight':2,'color':_HIGHLIGHT,'fillOpacity':.85},
            tooltip=folium.GeoJsonTooltip(fields=['name_cn','preview_text'], labels=False,
                                         style=_TOOLTIP_CSS),
            popup=folium.GeoJsonPopup(fields=['name_cn','preview_text'], labels=False,
                                     style=_POPUP_CSS)).add_to(m)
        folium.GeoJson(_simplified_boundaries(0), name='国界',
            style_function=lambda f: {'color':'#6f8a8f','weight':1.2,'fill':False}).add_to(m)
        m.fit_bounds(layer.get_bounds(), padding=(12, 12))
        # iframe尺寸随响应式布局改变后重新适配国界，防止预览裁掉南北两端。
        m.get_root().script.add_child(folium.Element(
            'setTimeout(function(){'
            f'var map={m.get_name()},boundary={layer.get_name()};'
            'function fitPreview(){map.invalidateSize();map.fitBounds(boundary.getBounds(),{padding:[12,12]});}'
            'fitPreview();window.addEventListener("resize",function(){requestAnimationFrame(fitPreview);});'
            'boundary.eachLayer(function(region){var node=region.getElement&&region.getElement();'
            'if(!node)return;var props=region.feature.properties;node.setAttribute("tabindex","0");'
            'node.setAttribute("role","button");node.setAttribute("aria-label",props.name_cn+"；"+props.preview_text);'
            'node.addEventListener("focus",function(){region.fire("mouseover",{latlng:region.getBounds().getCenter()},true);});'
            'node.addEventListener("blur",function(){region.fire("mouseout",{},true);});'
            'node.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();e.stopPropagation();region.fire("click",{latlng:region.getBounds().getCenter()},true);}});});'
            '},0);'))
        m.get_root().html.add_child(folium.Element(
            '<div class="home-map-legend" style="position:fixed;top:10px;right:10px;z-index:999;'
            'background:white;padding:5px 8px;border-radius:7px;font-size:11px;color:#24333b">'
            '规则烈度：低 → 高　<span style="background:linear-gradient(90deg,#286a4c,#895814,#af443c);'
            'display:inline-block;width:52px;height:6px"></span>　<span style="background:#c8d1cf">　</span> 无有效观测</div>'))
        return _localize_cdn(m._repr_html_())

    def generate_default_map(self) -> str:
        """生成默认地图（无历史数据时展示灰色行政区划）"""
        m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
        _add_basemap(m)
        try:
            folium.GeoJson(
                _simplified_boundaries(1),
                name="邦/省界",
                style_function=lambda f: {
                    "color": "#a7b8b5", "weight": 0.8,
                    "fillColor": _NO_DATA_FILL, "fillOpacity": 0.25,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=["NAME_1"], labels=False,
                    style=_TOOLTIP_CSS +
                          "pointer-events:none;"
                ),
            ).add_to(m)
        except Exception as e:
            logger.warning(f"[MapGen] 边界加载失败，使用无边界默认地图: {e}")

        m.get_root().html.add_child(folium.Element(_source_note_html(
            "暂无历史风险数据，展示行政区划底图（GADM 4.1）"
        )))
        return _localize_cdn(m._repr_html_())

    # ============================================================
    # 3. 事件密度（KDE）地图
    # ============================================================

    def generate_event_density_map(self, density: Dict, days: int = 7) -> str:
        """
        生成事件密度（KDE）地图：真实国界/省界 + 事件密度热力面

        :param density: analyzer.event_density 的 compute() 返回值
        :param days: 统计窗口（展示用）
        :return: HTML 字符串
        """
        m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
        _add_basemap(m)

        # 国界（简化版，加速渲染）
        folium.GeoJson(
            _simplified_boundaries(0),
            name="国界",
            style_function=lambda f: {
                "color": "#6f8a8f", "weight": 1.4, "fill": False,
            },
        ).add_to(m)

        # 省界（简化版，悬停显示名称）
        folium.GeoJson(
            _simplified_boundaries(1),
            name="邦/省界",
            style_function=lambda f: {
                "color": "#a7b8b5", "weight": 0.8,
                "dashArray": "4", "fill": False,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["NAME_1"], labels=False,
                style=_TOOLTIP_CSS +
                      "pointer-events:none;"
            ),
        ).add_to(m)

        # KDE 密度栅格层（matplotlib PNG 叠加，缩放无圆点伪影）
        z = density.get("comparable_z_matrix", density.get("z_matrix"))
        if z is not None and density.get("bbox"):
            data_uri = render_density_png(z, density["bbox"])
            folium.raster_layers.ImageOverlay(
                image=data_uri,
                bounds=density["bbox"],
                name="事件密度 (KDE)",
                opacity=0.85,
                interactive=False,
            ).add_to(m)
        elif density.get("grid"):
            # 兜底：旧点式热力（无 z_matrix 时）
            HeatMap(
                density["grid"],
                name="事件密度 (KDE)",
                radius=22, blur=18, max_zoom=11,
                gradient=dict(zip((0.2, 0.5, 0.8, 1.0), _KDE_COLORS))
            ).add_to(m)

        # 密度峰值标注
        if density.get("peak_lat") is not None:
            folium.CircleMarker(
                location=[density["peak_lat"], density["peak_lon"]],
                radius=6,
                color="#d4526a",
                fill=True,
                fill_opacity=0.9,
                tooltip=(
                    f"密度峰值: ({density['peak_lat']:.2f}, "
                    f"{density['peak_lon']:.2f})"
                )
            ).add_to(m)

        folium.LayerControl(collapsed=False).add_to(m)
        m.get_root().html.add_child(folium.Element(_kde_legend_html(density)))
        m.get_root().html.add_child(folium.Element(_source_note_html(
            f"报道事件密度: GDELT 近{days}天 "
            f"{density.get('event_count', 0)} 条事件 / "
            f"参与计算 {density.get('located_count', 0)} 条 / "
            f"多来源报道 {density.get('reported_multi_source_count', 0)} 条（不代表独立互证）· "
            "事件需被报道才会进入，热区反映报道关注度而非实际冲突密度 · 边界: GADM 4.1"
        )))
        return _localize_cdn(m._repr_html_())

    # ============================================================
    # 4. 提示地图（降级场景）
    # ============================================================

    def generate_notice_map(self, message: str) -> str:
        """生成带提示信息的默认地图（数据不足等降级场景）"""
        m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
        _add_basemap(m)
        try:
            folium.GeoJson(
                _simplified_boundaries(0),
                style_function=lambda f: {
                    "color": "#6f8a8f", "weight": 1.4, "fill": False,
                },
            ).add_to(m)
        except Exception:
            pass
        notice_html = (
            '<div style="position:fixed;top:60px;left:50%;transform:'
            'translateX(-50%);z-index:999;background:rgba(255,255,255,0.94);'
            'border:1px solid #f0c48a;padding:10px 18px;border-radius:12px;'
            'color:#24333b;font-size:13px;max-width:80%;'
            'box-shadow:0 12px 28px -16px rgba(36,51,59,0.45);' + _UI_FONT + '">'
            f'⚠️ {escape(str(message))}</div>'
        )
        m.get_root().html.add_child(folium.Element(notice_html))
        return _localize_cdn(m._repr_html_())

    # ============================================================
    # 工具方法
    # ============================================================

    @staticmethod
    def _score_text(item):
        label = escape(str(item.get('metric_label', '风险分')))
        sources = escape('、'.join(map(str, item.get('sources', []))) or '未标明')
        methods = escape('、'.join(item.get('location_methods', [])) or '未标明')
        events = item.get('events', [])
        evidence = '<br>'.join(escape(f"{e.get('date', '')} | {e.get('event_id', '--')} | {e.get('source', 'gdelt')} | {e.get('source_url', '')}") for e in events[:5])
        sample = item.get('sample_count')
        # 样本过少时显式提示：均值不稳定，避免把单条报道当成地区态势
        sample_note = '（样本偏少，结论不稳）' if isinstance(sample, int) and sample < 5 else ''
        return (f"{label} · {item['risk_score']:.1f} /100；样本 {sample if sample is not None else '--'}{sample_note}；"
                f"来源 {sources}；定位 {methods}；有效日 {item.get('valid_days', '--')}/{item.get('requested_days', '--')}"
                f"<br>事件证据（最多5条）：{evidence or '无'}")

    def _normalize_score(self, score: float) -> float:
        """
        风险分归一化到 0~1（兼容 0~100 分制与 0~1 比例两种输入）

        app.py 传入的是 0~100 分制；若上游改为比例值也能正确渲染，
        避免颜色/半径计算因量纲错误失真。
        """
        if not finite_number(score):
            raise ValueError('缺失或非有限风险分不能着色')
        return max(0.0, min(1.0, score / 100.0))

    def _risk_color(self, score: float) -> str:
        """3 档离散色（兼容保留；新渲染请使用 risk_color_continuous）"""
        if score >= 0.7:
            return "red"
        elif score >= 0.4:
            return "orange"
        else:
            return "green"


# 模块级单例
_map_instance = None
_map_lock = threading.Lock()


def get_map_generator() -> RiskMapGenerator:
    """获取全局地图生成器单例（线程安全）"""
    global _map_instance
    if _map_instance is None:
        with _map_lock:
            if _map_instance is None:
                _map_instance = RiskMapGenerator()
    return _map_instance


def render_grid_lisa_map(cells, report) -> str:
    """格网 LISA 聚类图（50km 等面积格网；HH 热点/LL 冷点/HL/LH/不显著灰）。

    cells: analyzer.grid_spatial.build_grid 输出；report: grid_spatial_report 输出。
    描述性局部空间关联，不代表因果或实际冲突密度。
    """
    m = folium.Map(location=MYANMAR_CENTER, zoom_start=6, tiles=None)
    _add_basemap(m)
    colors = {'HH': '#d73027', 'LL': '#4575b4', 'HL': '#fc8d59', 'LH': '#91bfdb', 'gray': '#d9d9d9'}
    labels = {'HH': 'HH 热点（高-高）', 'LL': 'LL 冷点（低-低）',
              'HL': 'HL 孤立高值', 'LH': 'LH 低值洼地', 'gray': '不显著'}
    units = {u['id']: u for u in (report.get('lisa') or {}).get('units', [])}
    for c in cells:
        u = units.get(c['id'], {})
        color = colors.get(u.get('color', 'gray'), '#d9d9d9')
        tip = (f"{c['id']} · 烈度和 {c.get('value', 0)} · 事件 {c.get('event_count', 0)}"
               f"<br>{labels.get(u.get('color', 'gray'), '不显著')}"
               + (f" · p={u['p_value']:.3f}" if u.get('p_value') is not None else ''))
        folium.GeoJson(
            c['geometry'].__geo_interface__,
            style_function=lambda f, col=color: {
                'fillColor': col, 'color': '#666', 'weight': 0.4, 'fillOpacity': 0.72},
            tooltip=tip,
        ).add_to(m)
    legend = ('<div style="position:fixed;bottom:24px;left:24px;z-index:9999;background:rgba(255,255,255,.92);'
              'padding:10px 12px;border-radius:6px;font-size:12px;line-height:1.7;border:1px solid #ccc">'
              '<b>LISA 聚类（p&lt;0.05）</b><br>')
    for k in ('HH', 'HL', 'LH', 'LL', 'gray'):
        legend += (f'<span style="display:inline-block;width:12px;height:12px;background:{colors[k]};'
                   f'margin-right:6px"></span>{labels[k]}<br>')
    legend += '</div>'
    m.get_root().html.add_child(folium.Element(legend))
    return _localize_cdn(m.get_root().render())
