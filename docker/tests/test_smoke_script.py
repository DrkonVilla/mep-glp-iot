from docker.scripts.smoke_test import default_targets, select_targets


def test_default_targets_keep_proxy_and_direct_paths_separate():
    targets = default_targets()
    assert targets["proxy"] == ("127.0.0.1", 1883)
    assert targets["direct"] == ("127.0.0.1", 1884)


def test_select_targets_can_limit_to_one_path():
    assert select_targets("proxy") == {"proxy": ("127.0.0.1", 1883)}
    assert select_targets("direct") == {"direct": ("127.0.0.1", 1884)}
    assert set(select_targets("both")) == {"proxy", "direct"}
