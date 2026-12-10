"""导航入口必须与产品开关一致：关掉的页面不能还挂在导航上。

文献中心、个人工作区在 ENABLE_* 关闭时接口返回 503，如果导航还露着入口，
用户点进去只会看到空白——这是评审提到的体验问题，这里用断言钉住。
"""
from utils.nav_groups import build


def _paths(groups):
    return {path for _, _, pages in groups for path, _ in pages if path}


def test_disabled_features_are_hidden():
    paths = _paths(build({'literature': False, 'workspace': False}))
    assert '/literature' not in paths
    assert '/workspace' not in paths


def test_enabled_features_are_visible():
    paths = _paths(build({'literature': True, 'workspace': True}))
    assert {'/literature', '/workspace'} <= paths


def test_group_heading_never_points_to_hidden_page():
    """研究资料/分析工作台的组标题指向可能被裁掉的页面，裁掉后必须改指向。"""
    for active in ({'literature': False, 'workspace': False},
                   {'literature': False, 'workspace': True},
                   {'literature': True, 'workspace': False}):
        for label, href, pages in build(active):
            visible = {path for path, _ in pages if path}
            assert href in visible, f'{label} 的组链接 {href} 不在可见入口中'


def test_unmapped_paths_stay_visible():
    paths = _paths(build({}))
    assert {'/map', '/trend', '/graph', '/guide', '/dashboard'} <= paths
