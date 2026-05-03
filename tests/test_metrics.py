from app.services.metrics import rmse, mae, bias, pearson_r, mre


def test_metrics_basic():
    observed = [1, 2, 3, 4]
    predicted = [1.1, 1.9, 3.2, 3.8]
    assert rmse(observed, predicted) > 0
    assert mae(observed, predicted) > 0
    assert abs(bias(observed, predicted)) < 0.1
    assert pearson_r(observed, predicted) > 0.98
    assert mre(observed, predicted) > 0
