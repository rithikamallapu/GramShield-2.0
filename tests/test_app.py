from streamlit.testing.v1 import AppTest
from core.report import export_csv
from core.geo import zones
from core.simulation import simulate
import pandas as pd
import io


def test_dashboard():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not app.exception
    for page in app.sidebar.radio[0].options:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception and not app.error


def test_export():
    m = simulate(zones()[0], n=500)
    r = pd.read_csv(io.BytesIO(export_csv(m, {}, "synthetic")))
    pd.testing.assert_frame_equal(m, r[m.columns], check_dtype=False)


def test_fog_and_hardware():
    app = AppTest.from_file("app.py", default_timeout=45).run()
    app.sidebar.selectbox[2].select("fog").run()
    assert any("Late recognition" in w.value for w in app.warning)
    app.sidebar.radio[0].set_value("Sensor Monitoring").run()
    app.radio(key="mode").set_value("Hardware").run()
    assert not app.exception and "disconnected" in app.info[0].value
    app.sidebar.radio[0].set_value("Comparative Simulation").run()
    app.toggle[0].set_value(True).run()
    assert not app.exception and len(app.dataframe) > 1
