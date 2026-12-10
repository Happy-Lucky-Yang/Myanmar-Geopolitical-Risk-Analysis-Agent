"""新手引导的契约测试：选择器、路由与文案不能静默失效。

`static/js/onboarding.js` 里的每个类别都通过 CSS 选择器锚定页面元素。
前端一旦改名或删掉这些类名，引导只会「安静地不出现」，不会报错——所以这里
用静态断言把契约钉住：改前端的人必须同时在引导里改选择器，否则 CI 失败。
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ONBOARDING = ROOT / 'static' / 'js' / 'onboarding.js'
TEMPLATES = ROOT / 'templates'
STATIC_JS = ROOT / 'static' / 'js'
APP_PY = ROOT / 'app.py'

# 引导自身会被扫描到，但它的选择器不该"自证"，因此排除
EXCLUDED = {ONBOARDING}


def _category_blocks():
    source = ONBOARDING.read_text(encoding='utf-8')
    start = source.index('const CATEGORIES')
    end = source.index('\n  ];', start)
    body = source[start:end]
    marks = [(m.start(), m.group(1)) for m in re.finditer(r"key:\s*'([^']+)'", body)]
    blocks = []
    for index, (position, key) in enumerate(marks):
        stop = marks[index + 1][0] if index + 1 < len(marks) else len(body)
        blocks.append((key, body[position:stop]))
    return blocks


def _frontend_sources():
    """模板与静态 JS 的全部文本，用于确认选择器里的类名/ID 仍然存在。"""
    chunks = []
    for pattern in ('templates/*.html', 'static/js/*.js'):
        for path in sorted(ROOT.glob(pattern)):
            if path in EXCLUDED:
                continue
            chunks.append(path.read_text(encoding='utf-8', errors='ignore'))
    return '\n'.join(chunks)


def _class_tokens(selector):
    """取出选择器里的类名/ID 片段；纯标签选择器（如 aside details）不参与。"""
    tokens = set()
    for part in selector.split(','):
        for token in re.findall(r'[#.][A-Za-z][\w-]*', part):
            tokens.add(token[1:])
        for token in re.findall(r'#([A-Za-z][\w-]*)', part):
            tokens.add(token)
    return tokens


def test_categories_parse():
    blocks = _category_blocks()
    assert len(blocks) >= 7, f'分类数量异常：{len(blocks)}'
    keys = [key for key, _ in blocks]
    assert len(keys) == len(set(keys)), f'类别键重复：{keys}'


def test_every_category_has_anchor_title_and_body():
    for key, block in _category_blocks():
        assert re.search(r"sel:\s*'[^']+'", block), f'{key} 缺少 sel'
        titles = re.findall(r"title:\s*'([^']+)'", block)
        bodies = re.findall(r"body:\s*'([^']+)'", block)
        assert titles, f'{key} 缺少 title'
        assert len(titles) == len(bodies), f'{key} 的 title 与 body 数量不一致'
        assert all(len(text.strip()) >= 8 for text in bodies), f'{key} 有过短的说明文案'


def test_every_selector_token_still_exists_in_frontend():
    """核心契约：引导里的每个类名/ID 都要在前端源码中出现。"""
    haystack = _frontend_sources()
    missing = []
    for key, block in _category_blocks():
        for selector in re.findall(r"sel:\s*'([^']+)'", block):
            for token in _class_tokens(selector):
                if token not in haystack:
                    missing.append(f'{key}: {selector} -> .{token}')
    assert not missing, '引导选择器在前端已不存在，需要同步改名：\n' + '\n'.join(missing)


def test_every_path_is_a_real_route():
    routes = set(re.findall(r"@app\.route\(\s*['\"]([^'\"]+)['\"]", APP_PY.read_text(encoding='utf-8')))
    declared = set()
    for _, block in _category_blocks():
        for group in re.findall(r'paths:\s*\[([^\]]*)\]', block):
            declared.update(re.findall(r"'([^']+)'", group))
    unknown = sorted(declared - routes)
    assert not unknown, f'app.py 里没有这些路由：{unknown}'


def test_category_keys_match_seen_storage_prefix():
    """记忆键依赖 key；前缀写死成常量，避免各处手拼字符串漂移。"""
    source = ONBOARDING.read_text(encoding='utf-8')
    assert "const KEY_SEEN = 'mmr-guide-seen:'" in source
    assert 'KEY_SEEN + currentUser' in source, '已看记录必须按账号区分'


def test_script_tag_loaded_with_same_version():
    nav = (TEMPLATES / '_nav.html').read_text(encoding='utf-8')
    login = (TEMPLATES / 'login.html').read_text(encoding='utf-8')
    nav_version = re.search(r"onboarding\.js\?v=([\w-]+)", nav)
    login_version = re.search(r"onboarding\.js\?v=([\w-]+)", login)
    assert nav_version, '_nav.html 没有引入引导脚本（除登录页外所有页面都靠它）'
    assert login_version, 'login.html 没有引入引导脚本（登录页提交时要点记录演示账号）'
    assert nav_version.group(1) == login_version.group(1), '两处 version 不一致会导致缓存错乱'


def test_no_anchor_missing_is_not_recorded_as_seen():
    """回归：本页没有锚点时不写已看记录，否则换到有该元素的页面就再也不弹了。"""
    source = ONBOARDING.read_text(encoding='utf-8')
    assert 'if (!collect(category).length) continue;' in source
    assert 'collect(cat).length' in source, '启动队列必须按本页锚点过滤'
