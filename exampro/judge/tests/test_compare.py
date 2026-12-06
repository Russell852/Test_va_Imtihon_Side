from sandbox import RunResult, classify, normalize, overall, same_output


def test_trailing_spaces_and_blank_lines_ignored():
    assert same_output("1 2  \n3\n\n\n", "1 2\n3")
    assert same_output("a\r\nb\r\n", "a\nb\n")


def test_inner_whitespace_matters():
    assert not same_output("1  2", "1 2")
    assert not same_output("\n1", "1")
    assert normalize("") == []


def test_classify_accepted_and_wrong():
    assert classify("0 0.01 0.00 0.02 3000", b"3\n", "3", 1000, 256)[0] == "accepted"
    assert classify("0 0.01 0.00 0.02 3000", b"4\n", "3", 1000, 256)[0] == "wrong_answer"


def test_classify_limits():
    assert classify(None, b"", "3", 1000, 256)[0] == "time_limit_exceeded"
    assert classify("152 2.00 0.00 2.10 3000", b"", "3", 1000, 256)[0] == "time_limit_exceeded"
    assert classify("0 1.20 0.00 1.30 3000", b"3", "3", 1000, 256)[0] == "time_limit_exceeded"
    assert classify("0 0.10 0.00 0.20 300000", b"3", "3", 1000, 256)[0] == "memory_limit_exceeded"
    assert classify("137 0.10 0.00 0.20 3000", b"", "3", 1000, 256)[0] == "memory_limit_exceeded"
    assert classify("153 0.10 0.00 0.20 3000", b"x", "3", 1000, 256)[0] == "output_limit_exceeded"
    assert classify("139 0.10 0.00 0.20 3000", b"", "3", 1000, 256)[0] == "runtime_error"
    assert classify("garbage", b"", "3", 1000, 256)[0] == "internal_error"


def test_overall_is_first_failure_in_order():
    results = [RunResult(2, False, "time_limit_exceeded"), RunResult(1, True, "accepted"), RunResult(3, False, "wrong_answer")]
    assert overall(results) == "time_limit_exceeded"
    assert overall([RunResult(1, True, "accepted")]) == "accepted"
