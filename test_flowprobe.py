"""Tests for FlowProbe."""
import json
import pandas as pd
from flowprobe import FlowProbe


def test_normal_merge_no_explosion():
    """1:1 merge keeps row count stable, no alert."""
    with FlowProbe(threshold=5.0) as fp:
        a = pd.DataFrame({"k": [1, 2, 3], "v": ["a", "b", "c"]})
        b = pd.DataFrame({"k": [1, 2, 3], "w": [10, 20, 30]})
        result = a.merge(b, on="k")
    assert len(result) == 3
    assert len(fp.records) == 1
    assert fp.records[0].row_ratio == 1.0
    assert not fp.has_explosions()


def test_cartesian_merge_triggers_explosion():
    """Many-to-many merge: 3x3=9 from 3 input rows => ratio 3.0 >= threshold 2.0."""
    with FlowProbe(threshold=2.0) as fp:
        a = pd.DataFrame({"k": [1, 1, 1], "v": range(3)})
        b = pd.DataFrame({"k": [1, 1, 1], "w": range(3)})
        result = a.merge(b, on="k")
    assert len(result) == 9
    assert fp.records[0].explosion is True
    assert fp.records[0].row_ratio == 3.0
    assert fp.has_explosions()


def test_concat_tracked_correctly():
    """pd.concat is patched and rows_before equals sum of inputs."""
    with FlowProbe(threshold=5.0) as fp:
        d1 = pd.DataFrame({"a": [1, 2]})
        d2 = pd.DataFrame({"a": [3, 4]})
        result = pd.concat([d1, d2])
    assert len(result) == 4
    assert len(fp.records) == 1
    assert fp.records[0].operation == "concat"
    assert fp.records[0].rows_before == 4
    assert fp.records[0].rows_after == 4
    assert not fp.has_explosions()


def test_join_tracked():
    """DataFrame.join is patched and recorded."""
    with FlowProbe(threshold=5.0) as fp:
        a = pd.DataFrame({"v": [10, 20]}, index=[0, 1])
        b = pd.DataFrame({"w": [30, 40]}, index=[0, 1])
        result = a.join(b)
    assert len(result) == 2
    assert fp.records[0].operation == "join"


def test_report_marks_explosion():
    """Report output contains operation name and BOOM marker."""
    with FlowProbe(threshold=2.0) as fp:
        a = pd.DataFrame({"k": [1, 1, 1], "v": range(3)})
        b = pd.DataFrame({"k": [1, 1, 1], "w": range(3)})
        a.merge(b, on="k")
    report = fp.report()
    assert "merge" in report
    assert "BOOM" in report


def test_json_output_is_valid():
    """to_json returns parseable JSON with correct fields."""
    with FlowProbe(threshold=5.0) as fp:
        a = pd.DataFrame({"k": [1], "v": [2]})
        b = pd.DataFrame({"k": [1], "w": [3]})
        a.merge(b, on="k")
    data = json.loads(fp.to_json())
    assert len(data) == 1
    assert data[0]["operation"] == "merge"
    assert "rows_before" in data[0]
    assert "explosion" in data[0]


def test_deactivate_restores_originals():
    """After deactivate, pandas operations are no longer tracked."""
    fp = FlowProbe()
    fp.activate()
    fp.deactivate()
    a = pd.DataFrame({"k": [1]})
    b = pd.DataFrame({"k": [1]})
    a.merge(b, on="k")
    assert len(fp.records) == 0


def test_multiple_operations_chained():
    """Multiple operations in one probe session are all recorded."""
    with FlowProbe(threshold=10.0) as fp:
        base = pd.DataFrame({"k": [1, 2], "v": ["a", "b"]})
        extra = pd.DataFrame({"k": [1, 2], "w": [10, 20]})
        merged = base.merge(extra, on="k")
        doubled = pd.concat([merged, merged])
    assert len(fp.records) == 2
    assert fp.records[0].operation == "merge"
    assert fp.records[1].operation == "concat"
