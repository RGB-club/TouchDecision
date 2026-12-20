import decision_state as ds


def test_build_leaves_out_empty_parts():
    assert ds.build() == {}
    assert ds.build(" room ", "hi", {"a": 1.0}, "key") == {
        "context": "room", "text": "hi", "values": {"a": 1.0}, "image": "key"}


def test_tables_and_values():
    assert ds.table_state([["a", "1"], ["b", "2"]]) == {"a": "1", "b": "2"}
    assert ds.table_state([["a", "b", "c"]]) == [["a", "b", "c"]]
    assert ds.rounded({"a": 0.12345, "b": float("nan"), "c": float("inf")}, 2) == {"a": 0.12}


def test_fingerprint():
    assert ds.fingerprint({"a": 1, "b": 2}, b"x") == ds.fingerprint({"b": 2, "a": 1}, b"x")
    assert ds.fingerprint("ab", "c") != ds.fingerprint("a", "bc")


def test_values_changed():
    assert ds.values_changed(None, {}, 0.1)
    assert ds.values_changed({"a": 0}, {"a": 0, "b": 0}, 0.1)
    assert not ds.values_changed({"a": 0.0}, {"a": 0.05}, 0.1)
    assert ds.values_changed({"a": 0.0}, {"a": 0.2}, 0.1)
    assert not ds.values_changed({"a": 0.5}, {"a": 0.5}, 0)


def test_image_size():
    assert ds.image_size(1920, 1080, 512) == (512, 288, (0, 0, 1, 1))
    w, h, (left, bottom, rw, rh) = ds.image_size(1000, 100, 500)
    assert (w, h, left, rw) == (500, 280, 0, 1)
    assert abs(bottom * 2 + rh - 1) < 1e-9 and round(rh * h) == 50
    assert max(ds.image_size(100, 100, 9999)[:2]) == 1568
    assert min(ds.image_size(1, 1, 1)[:2]) == 280
