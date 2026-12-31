"""Headless Streamlit integration checks (no external API or browser required)."""
from streamlit.testing.v1 import AppTest
import pytest

def start():
    app=AppTest.from_file('app.py',default_timeout=30).run()
    assert not app.exception
    return app

def test_retail_ui_and_simulator():
    app=start()
    assert app.metric[0].value=='1,002'
    corrections=app.multiselect[0]
    assert len(corrections.options)==3
    corrections.set_value(corrections.options).run()
    assert not app.exception
    metrics={m.label:m.value for m in app.metric}
    assert metrics['Original total']=='239,553.00'
    assert metrics['Scenario total']=='215,001.00'
    assert metrics['Relative change']=='-10.25%'
    assert len(app.get('download_button'))==4
    assert app.button[0].disabled

@pytest.mark.parametrize('source,metric',[('Financial transactions','amount'),('Public statistics','population')])
def test_dataset_switch(source,metric):
    app=start()
    app.sidebar.selectbox[0].set_value(source).run()
    assert not app.exception
    assert app.sidebar.selectbox[1].value==metric
    assert app.metric[0].value=='1,002'

def test_evaluation_and_ml_toggle():
    app=start()
    app.radio[0].set_value('Spike-only ML comparison').run()
    assert not app.exception
    app.sidebar.checkbox[0].uncheck().run()
    assert not app.exception
