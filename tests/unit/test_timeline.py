from storyscene.planning.timeline import seconds_to_frame


def test_seconds_to_frame_at_zero():
    assert seconds_to_frame(0, 24) == 1


def test_seconds_to_frame_one_second():
    assert seconds_to_frame(1, 24) == 25