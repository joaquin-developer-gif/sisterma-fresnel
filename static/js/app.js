
const $ = (id) => document.getElementById(id);

async function postJSON(url, data) {
    const response = await fetch(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
    });

    const body = await response.json();

    if (!response.ok) {
        throw new Error(body.detail || "Ocurrió un error inesperado.");
    }

    return body;
}

function renderResult(data) {
    $("fresnel").textContent = `${data.fresnel_m} m`;
    $("fresnel60").textContent = `${data.fresnel_60_m} m`;
    $("fspl").textContent = `${data.fspl_db} dB`;

    const qualityPanel = $("qualityPanel");
    qualityPanel.className = `quality-panel ${data.status_key}`;
    qualityPanel.textContent = `${data.status} - ${data.status_message}`;

    $("diagnostic").textContent = data.diagnostic;

    const recommendations = $("recommendations");
    recommendations.innerHTML = "";

    data.recommendations.forEach((item) => {
        const li = document.createElement("li");
        li.textContent = item;
        recommendations.appendChild(li);
    });
}

async function calculate() {
    try {
        const data = await postJSON("/api/calculate", {
            distance_km: $("distance").value,
            frequency_ghz: $("frequency").value,
        });

        renderResult(data);
    } catch (error) {
        alert(error.message);
    }
}

async function simulate() {
    try {
        const data = await postJSON("/api/calculate", {
            distance_km: $("distance").value,
            frequency_ghz: $("frequency").value,
            antenna_a_m: $("antennaA").value,
            antenna_b_m: $("antennaB").value,
        });

        renderResult(data);
    } catch (error) {
        alert(error.message);
    }
}

function clearAll() {
    $("distance").value = "";
    $("frequency").value = "";
    $("antennaA").value = "";
    $("antennaB").value = "";

    $("fresnel").textContent = "--";
    $("fresnel60").textContent = "--";
    $("fspl").textContent = "--";

    $("qualityPanel").className = "quality-panel neutral";
    $("qualityPanel").textContent = "Esperando cálculo...";

    $("diagnostic").textContent = "Todavía no hay diagnóstico.";
    $("recommendations").innerHTML = "<li>Calculá un enlace para ver recomendaciones.</li>";
}

function appendChatMessage(type, text) {
    const div = document.createElement("div");
    div.className = type === "user" ? "user-msg" : "assistant-msg";
    div.textContent = text;

    $("chatBox").appendChild(div);
    $("chatBox").scrollTop = $("chatBox").scrollHeight;
}

async function sendChat() {
    const input = $("chatInput");
    const message = input.value.trim();

    if (!message) {
        alert("Escribí una consulta para el asistente.");
        return;
    }

    appendChatMessage("user", message);
    input.value = "";

    appendChatMessage("assistant", "Analizando tu consulta técnica...");

    try {
        const data = await postJSON("/api/chat", {
            message: message,
            model: $("model").value,
        });

        const chatBox = $("chatBox");
        chatBox.lastChild.textContent = data.response;
    } catch (error) {
        const chatBox = $("chatBox");
        chatBox.lastChild.textContent = error.message;
    }
}

$("calculateBtn").addEventListener("click", calculate);
$("simulateBtn").addEventListener("click", simulate);
$("clearBtn").addEventListener("click", clearAll);

$("exportBtn").addEventListener("click", () => {
    window.open("/api/report", "_blank");
});

$("sendChatBtn").addEventListener("click", sendChat);

$("chatInput").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        sendChat();
    }
});





