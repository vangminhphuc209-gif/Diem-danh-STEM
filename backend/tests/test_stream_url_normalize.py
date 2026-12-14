from app.services.camera_service import normalize_stream_url


def test_at_sign_in_password_is_encoded():
    assert (normalize_stream_url("rtsp://admin:Pass2026@@192.168.1.5:554/h264_stream")
            == "rtsp://admin:Pass2026%40@192.168.1.5:554/h264_stream")


def test_already_encoded_is_not_double_encoded():
    url = "rtsp://admin:Pass2026%40@192.168.1.5:554/h264_stream"
    assert normalize_stream_url(url) == url


def test_plain_url_unchanged():
    url = "rtsp://admin:ZAXXDE@192.168.1.5:554/live"
    assert normalize_stream_url(url) == url
    assert normalize_stream_url("rtsp://192.168.1.5:554/live") == "rtsp://192.168.1.5:554/live"
    assert normalize_stream_url("0") == "0"


def test_other_special_chars_encoded():
    assert (normalize_stream_url("rtsp://admin:a#b:c@10.0.0.2/ch1")
            == "rtsp://admin:a%23b%3Ac@10.0.0.2/ch1")
