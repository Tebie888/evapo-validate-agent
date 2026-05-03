# 数据格式说明

## 点尺度验证

字段：

- `date`：日期
- `site_id`：站点编号
- `observed_et`：地面观测或通量站 ET
- `product_et`：遥感产品 ET

## 面尺度验证

字段：

- `period`：月份或统计期
- `basin`：流域名称
- `precipitation`：降水量 P
- `runoff`：径流量 Q
- `storage_change`：储量变化 ΔS
- `product_et`：遥感产品 ET

系统计算：

```text
ETwb = P - Q - ΔS
closure_error = product_et - ETwb
relative_closure_error = closure_error / ETwb
```

## 过渡尺度验证

字段：

- `date`：事件日期
- `region`：区域
- `event_type`：事件类型，如 drought、heavy_rain、heatwave
- `severity`：事件严重度，建议 0-1
- `reference_anomaly`：参考异常值
- `product_anomaly`：产品异常值

系统计算：

```text
response_error = product_anomaly - reference_anomaly
weighted_error = abs(response_error) * severity
direction_match = sign(reference_anomaly) == sign(product_anomaly)
```
