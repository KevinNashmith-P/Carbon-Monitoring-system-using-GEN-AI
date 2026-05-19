window.DANGER_LIMITS = {
    co2: 1000,
    nh4: 25,
    alcohol: 300,
    acetone: 200,
    co: 50,
    lpg: 400,
    temperature: 50
};



let alarm = new Audio("/static/sounds/ambulance.mp3");
alarm.loop = true;
let alarmPlaying = false;


async function loadLive() {
    try {
        const res = await fetch("/api/live");
        const data = await res.json();

        if (data.error) return;

        let dangerDetected = data.danger;

        for (let key in data.values) {
            const el = document.getElementById(key);
            if (!el) continue;

            el.innerText = data.values[key];

            const card = el.closest(".sensor-card");
            if (data.values[key] > 0 && data.values[key] > window.DANGER_LIMITS?.[key]) {
                card.classList.add("danger");
            } else {
                card.classList.remove("danger");
            }
        }

        if (dangerDetected && !alarmPlaying) {
            alarm.play();
            alarmPlaying = true;
        }

        if (!dangerDetected && alarmPlaying) {
            alarm.pause();
            alarm.currentTime = 0;
            alarmPlaying = false;
        }

    } catch (e) {
        console.error("Live error", e);
    }
}

async function loadGraph(sensor) {
    const res = await fetch(`/api/graph/${sensor}`);
    const json = await res.json();

    const ctx = document.getElementById("graph").getContext("2d");

    if (window.chart) window.chart.destroy();

    window.chart = new Chart(ctx, {
        type: "line",
        data: {
            labels: json.labels,
            datasets: [{
                label: sensor.toUpperCase(),
                data: json.data,
                borderColor: "#00eaff",
                backgroundColor: "rgba(0,234,255,0.15)",
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { labels: { color: "#9adfff" } }
            },
            scales: {
                x: { ticks: { color: "#9adfff" } },
                y: { ticks: { color: "#9adfff" } }
            }
        }
    });
}

async function loadPrediction(sensor) {
    const res = await fetch(`/api/predict/${sensor}`);
    const data = await res.json();
    document.getElementById("prediction").innerText =
        `AI Prediction (${sensor}): ${data.prediction}`;
}

setInterval(loadLive, 3000);
window.onload = loadLive;
