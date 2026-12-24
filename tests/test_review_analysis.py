from slopcollect.review.analysis import ShapeClassifier, osa

TOP = {"requests", "flask", "pandas", "langchain", "google-cloud-storage", "numpy", "pyqt5", "setuptools"}
OTHER = {"express": "npm", "flask": "npm", "dplyr": "R", "gcc": "system"}  # flask trùng gói PyPI phổ biến -> bỏ
PYMODS = {"pkg-resources", "list", "rest-framework"}


def clf():
    return ShapeClassifier(TOP, OTHER, PYMODS, {"os", "json"})


def test_osa_distance():
    assert osa("requests", "requests") == 0
    assert osa("reqeusts", "requests") == 1  # đổi chỗ hai ký tự kề nhau
    assert osa("request", "requests") == 1
    assert osa("abc", "xyz") == 3


def test_shape_order_and_kinds():
    c = clf()
    assert c.classify("pandas-dataframe", "pandas.dataframe", False)[0] == "python_name"
    assert c.classify("os-pathx", "os.pathx", False)[0] == "python_name"
    assert c.classify("pkg-resources", "pkg_resources", False)[0] == "python_name"
    assert c.classify("list", "`list`", True)[0] == "python_name"
    assert c.classify("re-quests", "re-quests", True)[0] == "lookalike_blocked"
    assert c.classify("express", "express", False) == ("other_ecosystem", "npm")
    assert c.classify("dplyr", "dplyr", False) == ("other_ecosystem", "R")
    assert c.classify("gcc", "gcc", False) == ("other_ecosystem", "system")
    assert c.classify("python-flask", "python-flask", False) == ("affix_popular", "flask")
    assert c.classify("pandas-sdk", "pandas-sdk", False) == ("affix_popular", "pandas")
    assert c.classify("pyqt", "PyQt", False) == ("affix_popular", "pyqt5")
    assert c.classify("reqeusts", "reqeusts", False) == ("typo_popular", "requests")
    assert c.classify("pandsa", "pandsa", False)[0] == "novel"  # dưới 7 ký tự: không xét gõ nhầm
    assert c.classify("langchain-memory-store", "langchain-memory-store", False) == ("extend_popular", "langchain")
    assert c.classify("google-cloud-storage-sync", "x", False) == ("extend_popular", "google-cloud-storage")
    assert c.classify("fast-pandas-io", "fast-pandas-io", False)[0] == "novel"
    assert c.classify("zzqv-thing", "zzqv-thing", False)[0] == "novel"
