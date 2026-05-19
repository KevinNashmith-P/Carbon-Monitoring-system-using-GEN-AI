let chart;

async function updateLive() {
    const res = await fetch("/api/live");
    const data = await res.json();

    for (let k in data.values) {
        document.getElementById(k).innerText = data.values[k];
    }
}

async function loadGraph(sensor) {
    const res = await fetch(`/api/graph/${sensor}`);
    const values = await res.json();

    const ctx = document.getElementById("chart").getContext("2d");
    if (chart) chart.destroy();

    chart = new Chart(ctx, {
        type: "line",
        data: {
            labels: values.map((_, i) => i + 1),
            datasets: [{
                label: sensor.toUpperCase(),
                data: values,
                borderWidth: 2,
                tension: 0.4
            }]
        }
    });
}

setInterval(updateLive, 5000);
updateLive();
