let latestPayload = null;

const scaleEndpoint = {
    point: "/api/validate/point",
    basin: "/api/validate/basin",
    transition: "/api/validate/transition"
};

function setStatus(message, isError = false) {
    const el = document.getElementById("status");
    el.textContent = message;
    el.style.background = isError ? "#ffe8e8" : "#fff8e5";
    el.style.borderColor = isError ? "#ffb6b6" : "#f3dc9d";
    el.style.color = isError ? "#8f1d1d" : "#684c0c";
}

async function loadSample(scale) {
    setStatus("正在加载示例数据...");
    try {
        const res = await fetch(`/api/sample/${scale}`);
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || "示例数据加载失败");
        renderResult(data);
        setStatus("示例数据分析完成。你可以查看指标、Agent 诊断和报告摘要。");
    } catch (err) {
        setStatus(err.message, true);
    }
}

async function uploadAndValidate(scale) {
    const fileInput = document.getElementById(`${scale}File`);
    if (!fileInput.files.length) {
        setStatus("请先选择一个 CSV 文件。", true);
        return;
    }
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    setStatus("正在上传并分析数据...");
    try {
        const res = await fetch(scaleEndpoint[scale], { method: "POST", body: formData });
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || "分析失败");
        renderResult(data);
        setStatus("数据分析完成。结果已由后端真实计算生成。");
    } catch (err) {
        setStatus(err.message, true);
    }
}

function renderResult(payload) {
    latestPayload = payload;
    document.getElementById("exportBtn").disabled = false;
    renderCards(payload.result.summary || {});
    renderAgent(payload.agent_report || {});
    document.getElementById("reportText").textContent = payload.agent_report.summary_text || "暂无报告。";
    document.getElementById("jsonView").textContent = JSON.stringify(payload, null, 2);
    drawChart(payload.result);
}

function renderCards(summary) {
    const container = document.getElementById("summaryCards");
    const items = Object.entries(summary).slice(0, 4);
    container.innerHTML = items.map(([key, value]) => `
        <article class="card summary-card">
            <span>${formatKey(key)}</span>
            <strong>${value === null ? "-" : value}</strong>
        </article>
    `).join("");
}

function renderAgent(report) {
    const container = document.getElementById("agentSteps");
    const steps = report.steps || [];
    if (!steps.length) {
        container.innerHTML = "<p>暂无 Agent 诊断。</p>";
        return;
    }
    container.innerHTML = steps.map(step => `
        <div class="agent-step">
            <h4>${step.name}</h4>
            <p><strong>${step.role}</strong></p>
            <p>${step.conclusion}</p>
            <ul>${(step.actions || []).map(action => `<li>${action}</li>`).join("")}</ul>
        </div>
    `).join("");
}

function formatKey(key) {
    const map = {
        r: "相关系数 R",
        rmse: "RMSE",
        mae: "MAE",
        bias: "Bias",
        mre: "MRE",
        grade: "评级",
        count: "样本量",
        mean_observed: "观测均值",
        mean_product: "产品均值",
        mean_water_balance_et: "水量平衡ET",
        mean_product_et: "产品ET",
        mean_closure_error: "闭合误差",
        mean_abs_relative_closure_error: "相对闭合误差",
        mean_absolute_response_error: "响应误差",
        mean_weighted_error: "加权响应误差",
        direction_match_rate: "方向一致率"
    };
    return map[key] || key;
}

function drawChart(result) {
    const canvas = document.getElementById("chart");
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#fbfcf8";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    let rows = [];
    if (result.scale === "point") rows = result.monthly_series || [];
    if (result.scale === "basin") rows = result.by_basin || [];
    if (result.scale === "transition") rows = result.by_event_type || [];

    if (!rows.length) {
        ctx.fillStyle = "#637062";
        ctx.font = "18px Arial";
        ctx.fillText("暂无可视化数据", 40, 160);
        return;
    }

    const labels = rows.map(row => row.month || row.basin || row.event_type || "item");
    const values = rows.map(row => {
        if (result.scale === "point") return Number(row.product_et || 0);
        if (result.scale === "basin") return Math.abs(Number(row.relative_closure_error || 0));
        return Number(row.weighted_error || row.absolute_response_error || 0);
    });

    const max = Math.max(...values, 0.01);
    const left = 58, right = 30, bottom = 60, top = 35;
    const chartW = canvas.width - left - right;
    const chartH = canvas.height - top - bottom;
    const barW = Math.max(24, chartW / values.length * 0.55);

    ctx.strokeStyle = "#d9dfd2";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(left, top + chartH);
    ctx.lineTo(left + chartW, top + chartH);
    ctx.stroke();

    values.forEach((value, i) => {
        const x = left + i * (chartW / values.length) + (chartW / values.length - barW) / 2;
        const h = value / max * chartH;
        const y = top + chartH - h;
        ctx.fillStyle = "#267a4b";
        roundRect(ctx, x, y, barW, h, 8);
        ctx.fill();
        ctx.fillStyle = "#1f2a1e";
        ctx.font = "13px Arial";
        ctx.textAlign = "center";
        ctx.fillText(String(labels[i]).slice(0, 10), x + barW / 2, top + chartH + 24);
        ctx.fillText(value.toFixed(3), x + barW / 2, y - 8);
    });
}

function roundRect(ctx, x, y, width, height, radius) {
    const r = Math.min(radius, width / 2, height / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + width, y, x + width, y + height, r);
    ctx.arcTo(x + width, y + height, x, y + height, r);
    ctx.arcTo(x, y + height, x, y, r);
    ctx.arcTo(x, y, x + width, y, r);
    ctx.closePath();
}

async function exportReport() {
    if (!latestPayload) {
        setStatus("暂无可导出的结果。", true);
        return;
    }
    const res = await fetch("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ result: latestPayload.result, agent_report: latestPayload.agent_report })
    });
    if (!res.ok) {
        setStatus("导出失败。", true);
        return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "evapo_validate_report_bundle.zip";
    a.click();
    URL.revokeObjectURL(url);
}
