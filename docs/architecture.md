# 系统架构说明

EvapoValidate Agent 采用前后端分离思想组织代码，但部署时由 Flask 统一托管页面与 API。

## 架构层次

1. 前端交互层：`templates/index.html`、`static/css/style.css`、`static/js/app.js`
2. API 服务层：`app/routes/api.py`
3. 评价算法层：`app/services/metrics.py`、`point_validation.py`、`basin_balance.py`、`extreme_event.py`
4. Agent 诊断层：`app/services/agent_engine.py`
5. 报告导出层：`app/services/report_builder.py`
6. 文件安全层：`app/utils/file_guard.py`

## 评价流程

```text
CSV 上传
  ↓
字段校验与数值清洗
  ↓
按评价尺度调用算法
  ↓
生成指标结果
  ↓
Agent 解释误差与风险
  ↓
前端展示与报告导出
```

## 可扩展方向

- 增加 MOD16、PML-V2、FLUXCOM、GLEAM 等产品对比模块
- 接入 GeoTIFF 或 NetCDF 数据读取
- 增加流域边界 Shapefile/GeoJSON 空间裁剪
- 增加站点缓冲区像元聚合策略
- 接入本地大模型生成更详细的论文分析文本
