from views.join import join_note

WIFI = "Phones must be on the same Wi-Fi as this computer."
INTERNET = "Open it on any phone with internet."


def test_hosted_addresses_work_on_any_phone():
    assert join_note("https://skillswap-k9tu.onrender.com", web=True) == INTERNET
    assert join_note("http://skillswap.rf.gd", web=True) == INTERNET


def test_local_network_addresses_need_the_same_wifi():
    for url in ("http://192.168.1.20:8550", "http://10.0.0.5:8550", "http://172.16.4.2:8550",
                "http://127.0.0.1:8550", "http://localhost:8550"):
        assert join_note(url, web=True) == WIFI, url


def test_desktop_app_explains_how_to_start_web_mode():
    assert "flet run --web" in join_note("http://192.168.1.20:8550", web=False)
