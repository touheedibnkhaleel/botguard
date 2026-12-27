from botguard.cli import hash_ip


def test_hash_depends_on_salt():
    assert hash_ip("1.2.3.4", "s1") == hash_ip("1.2.3.4", "s1")
    assert hash_ip("1.2.3.4", "s1") != hash_ip("1.2.3.4", "s2")