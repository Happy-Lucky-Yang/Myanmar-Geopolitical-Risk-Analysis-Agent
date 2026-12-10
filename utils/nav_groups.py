"""顶部导航分组：按产品开关裁剪二级入口。

文献中心、个人工作区在开关关闭时，接口直接返回 503（见 product_api.py）。
入口照常露出来只会把人带进空页面，所以这里用与 /api/product/status
同一份开关（utils.product_features.flags）决定要不要渲染入口。
"""
from utils.product_features import flags

# 入口路径 -> 开关名；未列出的路径一律视为常开
FEATURE_PATHS = {
    '/literature': 'literature',
    '/workspace': 'workspace',
}

GROUPS = [
    ('态势总览', '/dashboard', [
        ('/dashboard', '综合态势'),
        ('/dashboard/indicators', '风险与指标'),
        ('/dashboard/events', '事件与证据'),
        ('/dashboard/data', '数据状态'),
    ]),
    ('时空分析', '/map', [
        (None, '地图与趋势'),
        ('/map', '风险地图'),
        ('/trend', '趋势分析'),
        ('/graph', '关系图谱'),
        (None, '统计与对照'),
        ('/spatial', '空间统计'),
        ('/multimodal', '多源对照'),
        ('/remote-sensing', '遥感影像'),
    ]),
    ('分析工作台', '/', [
        ('/', '文本分析'),
        ('/analysis/risk', '风险解读'),
        ('/workspace', '个人工作区'),
    ]),
    ('研究资料', '/literature', [
        ('/literature', '文献中心'),
        ('/research/methodology', '指标与计算方法'),
        ('/research/history', '历史背景'),
    ]),
    ('帮助', '/guide', [
        ('/guide', '使用说明'),
    ]),
]


def build(active=None):
    """返回裁剪后的导航分组；active 省略时读当前环境开关。"""
    active = flags() if active is None else active
    groups = []
    for label, href, pages in GROUPS:
        kept = [(path, title) for path, title in pages
                if not path or active.get(FEATURE_PATHS.get(path, ''), True)]
        # 一个可用入口都不剩的分组整组隐藏
        if not any(path for path, _ in kept):
            continue
        # 组标题原本指向的页面被裁掉时，改指向第一个仍可见的入口
        if href in FEATURE_PATHS and not active.get(FEATURE_PATHS[href], True):
            href = next(path for path, _ in kept if path)
        groups.append((label, href, kept))
    return groups
