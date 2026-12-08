const districtSelect = document.getElementById("districtSelect");
const ttsToggle = document.getElementById("ttsToggle");
const aiModeBadge = document.getElementById("aiModeBadge");

const startCallBtn = document.getElementById("startCallBtn");
const endCallBtn = document.getElementById("endCallBtn");
const ivrMicBtn = document.getElementById("ivrMicBtn");
const callStatusText = document.getElementById("callStatusText");
const callTimerEl = document.getElementById("callTimer");
const ivrTranscript = document.getElementById("ivrTranscript");

const waChat = document.getElementById("waChat");
const waTextInput = document.getElementById("waTextInput");
const waSendBtn = document.getElementById("waSendBtn");
const waMicBtn = document.getElementById("waMicBtn");
const plantPhotoInput = document.getElementById("plantPhotoInput");
const triggerAlertsBtn = document.getElementById("triggerAlertsBtn");

let audioEnabled = true;
let callActive = false;
let callSeconds = 0;
let callInterval = null;

ttsToggle.addEventListener("click", () => {
  audioEnabled = !audioEnabled;
  ttsToggle.textContent = audioEnabled ? "🔊 Audio On" : "🔇 Audio Off";
  ttsToggle.classList.toggle("active", audioEnabled);
  if (!audioEnabled && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
});

function speakTamil(textTa, textEn) {
  if (!audioEnabled || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const voices = window.speechSynthesis.getVoices();
  const tamilVoice = voices.find((v) => v.lang.toLowerCase().startsWith("ta"));
  const utter = new SpeechSynthesisUtterance(tamilVoice ? textTa : textEn || textTa);
  utter.lang = tamilVoice ? "ta-IN" : "en-IN";
  if (tamilVoice) utter.voice = tamilVoice;
  utter.rate = 0.95;
  window.speechSynthesis.speak(utter);
}

async function checkHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    aiModeBadge.textContent = data.ai_mode;
  } catch {
    aiModeBadge.textContent = "Offline";
  }
}

function appendIvrMessage(sender, ta, en = "") {
  const div = document.createElement("div");
  div.className = `ivr-msg ${sender}`;
  div.innerHTML = `<div class="ta">${ta}</div>${en ? `<div class="en">${en}</div>` : ""}`;
  ivrTranscript.appendChild(div);
  ivrTranscript.scrollTop = ivrTranscript.scrollHeight;
}

startCallBtn.addEventListener("click", async () => {
  callActive = true;
  callSeconds = 0;
  startCallBtn.disabled = true;
  endCallBtn.disabled = false;
  ivrMicBtn.disabled = false;
  callStatusText.textContent = "On Call • 1800-FARM-HELP";
  ivrTranscript.innerHTML = "";

  callInterval = setInterval(() => {
    callSeconds += 1;
    const mins = String(Math.floor(callSeconds / 60)).padStart(2, "0");
    const secs = String(callSeconds % 60).padStart(2, "0");
    callTimerEl.textContent = `${mins}:${secs}`;
  }, 1000);

  const res = await fetch("/api/dial/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ district: districtSelect.value }),
  });
  const data = await res.json();
  appendIvrMessage("system", data.reply_ta, data.reply_en);
  speakTamil(data.reply_ta, data.reply_en);
});

endCallBtn.addEventListener("click", () => {
  callActive = false;
  clearInterval(callInterval);
  startCallBtn.disabled = false;
  endCallBtn.disabled = true;
  ivrMicBtn.disabled = true;
  callStatusText.textContent = "Call Ended • 1800-FARM-HELP";
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  appendIvrMessage("system", "அழைப்பு முடிந்தது. நன்றி!", "Call ended. Thank you!");
});

document.querySelectorAll(".keypad .key").forEach((btn) => {
  btn.addEventListener("click", async () => {
    if (!callActive) {
      appendIvrMessage("system", "முதலில் Call பொத்தானை அழுத்தவும்.", "Press Call first to connect.");
      return;
    }
    const digit = btn.dataset.digit;
    appendIvrMessage("farmer", `Pressed [ ${digit} ]`);
    const res = await fetch("/api/dial/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ digit, district: districtSelect.value }),
    });
    const data = await res.json();
    appendIvrMessage("system", data.reply_ta, data.reply_en);
    speakTamil(data.reply_ta, data.reply_en);
    refreshDashboard();
  });
});

window.sendIvrSpeech = async (text) => {
  if (!callActive) {
    startCallBtn.click();
    await new Promise((r) => setTimeout(r, 350));
  }
  appendIvrMessage("farmer", `🎤 "${text}"`);
  const res = await fetch("/api/dial/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ speech_text: text, district: districtSelect.value }),
  });
  const data = await res.json();
  appendIvrMessage("system", data.reply_ta, data.reply_en);
  speakTamil(data.reply_ta, data.reply_en);
  refreshDashboard();
};

function startSpeechRecognition(onResult) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    alert("Browser speech recognition not supported here. Use Chrome/Edge or the quick prompt buttons.");
    return;
  }
  const rec = new SpeechRec();
  rec.lang = "ta-IN";
  rec.interimResults = false;
  rec.onresult = (e) => {
    const transcript = e.results[0][0].transcript;
    onResult(transcript);
  };
  rec.start();
}

ivrMicBtn.addEventListener("click", () => startSpeechRecognition(window.sendIvrSpeech));
waMicBtn.addEventListener("click", () =>
  startSpeechRecognition((transcript) => sendWhatsAppText(transcript, true))
);

function appendWaMessage(type, ta, en = "", imageUrl = null) {
  const div = document.createElement("div");
  div.className = `wa-msg ${type}`;
  let html = "";
  if (imageUrl) {
    html += `<img class="preview" src="${imageUrl}" alt="Plant photo" />`;
  }
  html += `<div class="ta">${ta}</div>`;
  if (en) {
    html += `<div class="en">${en}</div>`;
  }
  div.innerHTML = html;
  waChat.appendChild(div);
  waChat.scrollTop = waChat.scrollHeight;
}

async function sendWhatsAppText(text, isVoiceNote = false) {
  if (!text.trim()) return;
  appendWaMessage("user", isVoiceNote ? `🎤 ${text}` : text);
  const res = await fetch("/api/whatsapp/simulate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      text,
      district: districtSelect.value,
      is_voice_note: isVoiceNote,
    }),
  });
  const data = await res.json();
  appendWaMessage("bot", data.reply_ta, data.reply_en);
  refreshDashboard();
}

window.sendWaQuick = (text) => sendWhatsAppText(text, false);

waSendBtn.addEventListener("click", () => {
  const txt = waTextInput.value;
  waTextInput.value = "";
  sendWhatsAppText(txt);
});

waTextInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") waSendBtn.click();
});

plantPhotoInput.addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const previewUrl = URL.createObjectURL(file);
  appendWaMessage("user", `📷 Uploaded plant photo: ${file.name}`, "", previewUrl);

  const formData = new FormData();
  formData.append("file", file);
  formData.append("note", file.name);
  formData.append("channel", "whatsapp");

  const res = await fetch("/api/brain/plant-diagnosis", {
    method: "POST",
    body: formData,
  });
  const data = await res.json();
  appendWaMessage(
    "bot",
    `🌿 ${data.crop_name} — ${data.disease_name} (${data.confidence})\n${data.advice_ta}`,
    `${data.source} • ${data.advice_en}`
  );
  plantPhotoInput.value = "";
  refreshDashboard();
});

triggerAlertsBtn.addEventListener("click", async () => {
  const res = await fetch("/api/brain/price-alerts/trigger", { method: "POST" });
  const data = await res.json();
  if (data.triggered_count === 0) {
    appendWaMessage(
      "alert",
      "விலை எச்சரிக்கை: தற்போது செயலில் உள்ள சந்தாக்கள் இல்லை. முதலில் '+ Price Alert' அழுத்தவும்.",
      "No active price alerts matched. Click '+ Price Alert' in WhatsApp first."
    );
    return;
  }
  data.notifications.forEach((n) => {
    appendWaMessage("alert", n.message_ta, n.message_en);
  });
});

async function refreshDashboard() {
  try {
    const res = await fetch("/api/brain/dashboard");
    const d = await res.json();

    document.getElementById("complaintCount").textContent = d.complaints.length;
    document.getElementById("diagnosisCount").textContent = d.diagnoses.length;
    document.getElementById("alertCount").textContent = d.price_alerts.length;
    document.getElementById("logCount").textContent = d.logs.length;

    const cList = document.getElementById("complaintsList");
    cList.classList.toggle("empty", d.complaints.length === 0);
    cList.innerHTML = d.complaints.length
      ? d.complaints
          .map(
            (c) =>
              `<div class="list-item"><strong>${c.tracking_id}</strong> (${c.channel}) • ${c.district}<br>${c.category} — <em>${c.status}</em></div>`
          )
          .join("")
      : "No complaints yet.";

    const dList = document.getElementById("diagnosesList");
    dList.classList.toggle("empty", d.diagnoses.length === 0);
    dList.innerHTML = d.diagnoses.length
      ? d.diagnoses
          .map(
            (x) =>
              `<div class="list-item"><strong>${x.crop_name}</strong>: ${x.disease_name} (${x.confidence})<br>Follow-up: ${x.follow_up_status}</div>`
          )
          .join("")
      : "Upload a plant photo in WhatsApp to test.";

    const aList = document.getElementById("alertsList");
    aList.classList.toggle("empty", d.price_alerts.length === 0);
    aList.innerHTML = d.price_alerts.length
      ? d.price_alerts
          .map(
            (a) =>
              `<div class="list-item"><strong>${a.crop}</strong> (${a.district}) • Target ₹${a.target_price_per_kg}/kg</div>`
          )
          .join("")
      : "No active price alerts.";

    const lList = document.getElementById("logsList");
    lList.classList.toggle("empty", d.logs.length === 0);
    lList.innerHTML = d.logs.length
      ? d.logs
          .map(
            (l) =>
              `<div class="list-item"><strong>[${l.channel}]</strong> ${l.intent}: "${l.user_input}"</div>`
          )
          .join("")
      : "Waiting for calls or messages...";
  } catch (err) {
    console.error("Dashboard refresh failed", err);
  }
}

checkHealth();
refreshDashboard();
