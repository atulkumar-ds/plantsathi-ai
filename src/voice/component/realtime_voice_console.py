"""Real-Time Voice Console Component for PlantSathi AI.

Generates self-contained HTML5/JavaScript client with:
- Google Search-style circular pulsing microphone button.
- Live Web Audio API capturing 16kHz mono PCM stream.
- WebSocket streaming client (ws://127.0.0.1:8503).
- Real-time live transcription panel (progressive incremental text).
- Audio level volume waveform visualization.
- Auto-submit countdown upon silence detection.
- Continuous conversation loop (with microphone muting during TTS).
- Verifiable citation cards matching PlantSathi design.
"""

from typing import Any, Dict, List, Optional
from src.core.config import settings


def render_voice_console_html(
    ws_host: str = "127.0.0.1",
    ws_port: int = 8503,
    available_docs: Optional[List[str]] = None,
    default_lang: str = "auto",
    default_resp_lang: str = "en"
) -> str:
    """Generate self-contained HTML/JS/CSS for real-time streaming voice copilot."""
    docs = available_docs or ["All Documents"]
    docs_options_html = "\n".join([f'<option value="{d}">{d}</option>' for d in docs])

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PlantSathi Voice Console</title>
<style>
    * {{
        box-sizing: border-box;
        margin: 0;
        padding: 0;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}
    body {{
        background-color: #0F172A;
        color: #F8FAFC;
        padding: 16px;
    }}
    .console-container {{
        max-width: 900px;
        margin: 0 auto;
        background-color: #1E293B;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 24px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
    }}
    /* Top Controls Row */
    .controls-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 24px;
        padding-bottom: 16px;
        border-bottom: 1px solid #334155;
    }}
    .control-group {{
        display: flex;
        flex-direction: column;
        gap: 4px;
        min-width: 140px;
    }}
    .control-label {{
        font-size: 0.75rem;
        font-weight: 600;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}
    select, input[type="text"] {{
        background-color: #0F172A;
        color: #E2E8F0;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 8px 12px;
        font-size: 0.88rem;
        outline: none;
    }}
    select:focus, input[type="text"]:focus {{
        border-color: #38BDF8;
    }}
    .toggle-group {{
        display: flex;
        gap: 16px;
        align-items: center;
    }}
    .toggle-label {{
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 0.85rem;
        color: #E2E8F0;
        cursor: pointer;
    }}
    input[type="checkbox"] {{
        accent-color: #0284C7;
        width: 16px;
        height: 16px;
        cursor: pointer;
    }}

    /* Microphone Central Arena */
    .mic-arena {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 20px 0;
        position: relative;
    }}
    .mic-wrapper {{
        position: relative;
        width: 100px;
        height: 100px;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .mic-ripple {{
        position: absolute;
        width: 100%;
        height: 100%;
        border-radius: 50%;
        background-color: rgba(2, 132, 199, 0.25);
        transform: scale(1);
        transition: transform 0.1s ease-out, background-color 0.2s ease;
        pointer-events: none;
    }}
    .mic-btn {{
        position: relative;
        width: 80px;
        height: 80px;
        border-radius: 50%;
        border: none;
        background: linear-gradient(135deg, #0284C7, #0369A1);
        color: #FFFFFF;
        font-size: 32px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        box-shadow: 0 4px 14px rgba(2, 132, 199, 0.4);
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        outline: none;
        z-index: 2;
    }}
    .mic-btn:hover {{
        transform: scale(1.05);
        background: linear-gradient(135deg, #38BDF8, #0284C7);
    }}
    .mic-btn.active {{
        background: linear-gradient(135deg, #EF4444, #B91C1C);
        box-shadow: 0 0 20px rgba(239, 68, 68, 0.6);
        animation: pulse-red 1.5s infinite;
    }}
    @keyframes pulse-red {{
        0% {{ box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.6); }}
        70% {{ box-shadow: 0 0 0 16px rgba(239, 68, 68, 0); }}
        100% {{ box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }}
    }}

    .status-text {{
        margin-top: 14px;
        font-size: 0.95rem;
        font-weight: 500;
        color: #94A3B8;
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .status-badge {{
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #64748B;
    }}
    .status-badge.listening {{ background-color: #EF4444; animation: blink 1s infinite; }}
    .status-badge.processing {{ background-color: #38BDF8; }}
    .status-badge.speaking {{ background-color: #10B981; }}
    @keyframes blink {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.3; }}
    }}

    /* Live Transcription Box */
    .transcript-box {{
        margin-top: 18px;
        background-color: #0F172A;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 16px 20px;
        min-height: 80px;
        font-size: 1.15rem;
        line-height: 1.5;
        color: #F8FAFC;
        position: relative;
        word-break: break-word;
    }}
    .transcript-placeholder {{
        color: #475569;
        font-style: italic;
    }}
    .partial-text {{
        color: #E2E8F0;
    }}
    .interim-dot {{
        display: inline-block;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background-color: #38BDF8;
        margin-left: 4px;
        animation: blink 0.8s infinite;
    }}

    /* Question Review / Action Bar */
    .action-bar {{
        display: flex;
        gap: 10px;
        margin-top: 14px;
        align-items: center;
    }}
    .btn {{
        background-color: #0284C7;
        color: #FFFFFF;
        border: none;
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 0.88rem;
        font-weight: 600;
        cursor: pointer;
        transition: background-color 0.2s;
        display: flex;
        align-items: center;
        gap: 6px;
    }}
    .btn:hover {{ background-color: #0369A1; }}
    .btn-secondary {{
        background-color: #334155;
        color: #E2E8F0;
    }}
    .btn-secondary:hover {{ background-color: #475569; }}
    .btn-danger {{
        background-color: #DC2626;
        color: #FFFFFF;
    }}
    .btn-danger:hover {{ background-color: #B91C1C; }}

    /* RAG Answer Display */
    .answer-container {{
        margin-top: 24px;
        border-top: 1px solid #334155;
        padding-top: 20px;
        display: none;
    }}
    .answer-header {{
        font-size: 0.95rem;
        font-weight: 600;
        color: #38BDF8;
        margin-bottom: 10px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }}
    .answer-body {{
        background-color: #0F172A;
        border: 1px solid #0284C7;
        border-radius: 8px;
        padding: 16px 20px;
        font-size: 0.95rem;
        line-height: 1.6;
        color: #F8FAFC;
        white-space: pre-wrap;
        margin-bottom: 16px;
    }}

    /* Citations */
    .citation-list {{
        display: flex;
        flex-direction: column;
        gap: 8px;
        margin-top: 12px;
    }}
    .citation-card {{
        background-color: #0F172A;
        border: 1px solid #334155;
        border-left: 4px solid #0284C7;
        border-radius: 6px;
        padding: 10px 14px;
    }}
    .cit-head {{
        display: flex;
        gap: 8px;
        align-items: center;
        font-size: 0.82rem;
        margin-bottom: 4px;
    }}
    .cit-badge {{
        background-color: #0284C7;
        color: #FFF;
        font-weight: 700;
        padding: 2px 6px;
        border-radius: 4px;
    }}
    .cit-doc {{ color: #38BDF8; font-weight: 600; }}
    .cit-page {{ color: #94A3B8; }}
    .cit-match {{ color: #10B981; margin-left: auto; font-weight: 600; }}
    .cit-snippet {{
        font-family: Consolas, monospace;
        font-size: 0.8rem;
        color: #CBD5E1;
        line-height: 1.4;
    }}

    /* Audio Player */
    .audio-player-bar {{
        display: flex;
        align-items: center;
        gap: 12px;
        margin-top: 12px;
        padding: 10px 14px;
        background-color: #0F172A;
        border: 1px solid #334155;
        border-radius: 6px;
    }}
    .speaking-indicator {{
        display: flex;
        align-items: center;
        gap: 4px;
        height: 16px;
    }}
    .wave-bar {{
        width: 3px;
        height: 100%;
        background-color: #10B981;
        border-radius: 2px;
        animation: sound-wave 0.8s infinite ease-in-out alternate;
    }}
    .wave-bar:nth-child(2) {{ animation-delay: 0.2s; height: 60%; }}
    .wave-bar:nth-child(3) {{ animation-delay: 0.4s; height: 80%; }}
    @keyframes sound-wave {{
        0% {{ transform: scaleY(0.3); }}
        100% {{ transform: scaleY(1); }}
    }}

    .connection-status {{
        font-size: 0.75rem;
        color: #64748B;
        text-align: right;
        margin-top: 12px;
    }}
</style>
</head>
<body>

<div class="console-container">
    <!-- Top Configuration Bar -->
    <div class="controls-row">
        <div class="control-group">
            <span class="control-label">Spoken Language</span>
            <select id="spokenLang">
                <option value="auto">Auto-Detect (Whisper)</option>
                <option value="en">English</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="te">Telugu (తెలుగు)</option>
            </select>
        </div>

        <div class="control-group">
            <span class="control-label">Answer Language</span>
            <select id="responseLang">
                <option value="en">English</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="te">Telugu (తెలుగు)</option>
            </select>
        </div>

        <div class="control-group">
            <span class="control-label">Document Scope</span>
            <select id="docScope">
                {docs_options_html}
            </select>
        </div>

        <div class="toggle-group">
            <label class="toggle-label" title="Submits question automatically after 1.2s silence">
                <input type="checkbox" id="autoSubmitToggle" checked> Auto-Submit
            </label>
            <label class="toggle-label" title="Speaks answer aloud using Windows SAPI5">
                <input type="checkbox" id="autoSpeakToggle" checked> Auto-Speak
            </label>
            <label class="toggle-label" title="Keeps listening for next question after speaking answer">
                <input type="checkbox" id="continuousToggle"> Continuous Mode
            </label>
        </div>
    </div>

    <!-- Center Microphone Arena -->
    <div class="mic-arena">
        <div class="mic-wrapper">
            <div class="mic-ripple" id="micRipple"></div>
            <button class="mic-btn" id="micBtn" title="Click to speak">🎙️</button>
        </div>
        <div class="status-text" id="statusText">
            <span class="status-badge" id="statusBadge"></span>
            <span id="statusLabel">Click microphone to speak</span>
            <span id="timerLabel" style="color: #64748B; font-size: 0.85rem; margin-left: 6px;"></span>
        </div>
    </div>

    <!-- Live Streaming Transcript Panel -->
    <div class="transcript-box" id="transcriptBox">
        <span class="transcript-placeholder" id="placeholder">Words will appear here as you speak...</span>
        <span class="partial-text" id="transcriptText"></span>
        <span class="interim-dot" id="interimDot" style="display:none;"></span>
    </div>

    <!-- Review & Action Bar -->
    <div class="action-bar" id="actionBar">
        <button class="btn" id="askBtn" style="display:none;">🚀 Submit Question to PlantSathi</button>
        <button class="btn btn-secondary" id="editBtn" style="display:none;">✏️ Edit</button>
        <button class="btn btn-danger" id="stopBtn" style="display:none;">⏹️ Stop Listening</button>
        <button class="btn btn-secondary" id="resetBtn">🔄 Reset</button>
    </div>

    <!-- Grounded Answer & Citations Area -->
    <div class="answer-container" id="answerContainer">
        <div class="answer-header">
            <span>💡 Grounded Technical Answer</span>
            <span id="latencyBadge" style="color:#10B981; font-size: 0.82rem;"></span>
        </div>
        <div class="answer-body" id="answerBody"></div>

        <!-- Audio Player & Controls -->
        <div class="audio-player-bar" id="audioPlayerBar" style="display:none;">
            <div class="speaking-indicator" id="speakingWave" style="display:none;">
                <div class="wave-bar"></div><div class="wave-bar"></div><div class="wave-bar"></div>
            </div>
            <span id="audioStatusText" style="font-size: 0.88rem; color:#E2E8F0;">Audio Response</span>
            <button class="btn btn-secondary" id="replayAudioBtn" style="margin-left:auto; padding: 4px 10px; font-size: 0.8rem;">🔊 Replay</button>
            <button class="btn btn-danger" id="stopAudioBtn" style="padding: 4px 10px; font-size: 0.8rem;">⏹️ Stop Audio</button>
        </div>

        <div id="ttsNotice" style="margin-top: 8px; font-size: 0.82rem; color: #94A3B8; display:none;"></div>

        <!-- Citations List -->
        <div class="citation-list" id="citationsList"></div>
    </div>

    <div class="connection-status" id="connStatus">
        🔒 PlantSathi Offline Voice WebSocket: <span id="wsStatus">Connecting to 127.0.0.1:{ws_port}...</span>
    </div>
</div>

<script>
// ==========================================
// CLIENT JAVASCRIPT: WEB AUDIO & WEBSOCKET
// ==========================================
(function() {{
    const WS_URL = "ws://{ws_host}:{ws_port}";
    let ws = null;
    let audioContext = null;
    let mediaStream = null;
    let audioProcessor = null;
    let isListening = false;
    let isAudioPlaying = false;
    let currentAudio = null;
    let recordingStartTime = 0;
    let timerInterval = null;
    let finalizedText = "";

    // DOM Elements
    const micBtn = document.getElementById("micBtn");
    const micRipple = document.getElementById("micRipple");
    const statusLabel = document.getElementById("statusLabel");
    const statusBadge = document.getElementById("statusBadge");
    const timerLabel = document.getElementById("timerLabel");
    const transcriptText = document.getElementById("transcriptText");
    const placeholder = document.getElementById("placeholder");
    const interimDot = document.getElementById("interimDot");
    const askBtn = document.getElementById("askBtn");
    const editBtn = document.getElementById("editBtn");
    const stopBtn = document.getElementById("stopBtn");
    const resetBtn = document.getElementById("resetBtn");
    const answerContainer = document.getElementById("answerContainer");
    const answerBody = document.getElementById("answerBody");
    const latencyBadge = document.getElementById("latencyBadge");
    const citationsList = document.getElementById("citationsList");
    const audioPlayerBar = document.getElementById("audioPlayerBar");
    const replayAudioBtn = document.getElementById("replayAudioBtn");
    const stopAudioBtn = document.getElementById("stopAudioBtn");
    const speakingWave = document.getElementById("speakingWave");
    const ttsNotice = document.getElementById("ttsNotice");
    const wsStatus = document.getElementById("wsStatus");

    const spokenLang = document.getElementById("spokenLang");
    const responseLang = document.getElementById("responseLang");
    const docScope = document.getElementById("docScope");
    const autoSubmitToggle = document.getElementById("autoSubmitToggle");
    const autoSpeakToggle = document.getElementById("autoSpeakToggle");
    const continuousToggle = document.getElementById("continuousToggle");

    // Initialize WebSocket Connection
    function connectWebSocket() {{
        try {{
            ws = new WebSocket(WS_URL);
            ws.binaryType = "arraybuffer";

            ws.onopen = function() {{
                wsStatus.textContent = "🟢 Connected (127.0.0.1:{ws_port})";
                wsStatus.style.color = "#10B981";
            }};

            ws.onclose = function() {{
                wsStatus.textContent = "🔴 Disconnected. Retrying in 2s...";
                wsStatus.style.color = "#EF4444";
                if (isListening) stopCapture();
                setTimeout(connectWebSocket, 2000);
            }};

            ws.onerror = function(err) {{
                wsStatus.textContent = "⚠️ Connection error";
                wsStatus.style.color = "#F59E0B";
            }};

            ws.onmessage = function(event) {{
                handleServerMessage(JSON.parse(event.data));
            }};
        }} catch(e) {{
            wsStatus.textContent = "Error: " + e.message;
        }}
    }}

    // Handle JSON messages from Voice Stream Server
    function handleServerMessage(msg) {{
        switch(msg.type) {{
            case "connected":
                console.log("[Voice WS]", msg.message);
                break;

            case "state_change":
                handleStateChange(msg.state);
                if (msg.continuous_resumed && continuousToggle.checked && !isListening) {{
                    startCapture();
                }}
                break;

            case "partial_transcript":
                if (msg.text) {{
                    placeholder.style.display = "none";
                    transcriptText.textContent = msg.text;
                    interimDot.style.display = "inline-block";
                    finalizedText = msg.text;
                    askBtn.style.display = "inline-flex";
                    editBtn.style.display = "inline-flex";

                    // Animate volume ripple based on speech energy
                    if (msg.rms) {{
                        const scale = Math.min(2.2, 1.0 + msg.rms * 15);
                        micRipple.style.transform = `scale(${{scale}})`;
                    }}
                }}
                break;

            case "final_transcript":
                interimDot.style.display = "none";
                if (msg.text) {{
                    placeholder.style.display = "none";
                    transcriptText.textContent = msg.text;
                    finalizedText = msg.text;
                    askBtn.style.display = "inline-flex";
                    editBtn.style.display = "inline-flex";
                }}
                if (msg.auto_submitting) {{
                    setStatus("Searching technical manuals...", "processing");
                }} else {{
                    setStatus("Speech complete. Click Submit to ask.", "processing");
                }}
                break;

            case "rag_status":
                setStatus(msg.message, "processing");
                break;

            case "rag_answer":
                displayAnswer(msg);
                break;

            case "audio_ready":
                playAudioResponse(msg.audio_b64, msg.compat);
                break;

            case "rag_error":
                setStatus("Error: " + msg.message, "processing");
                break;
        }}
    }}

    function handleStateChange(state) {{
        switch(state) {{
            case "listening":
                setStatus("Listening... Speak now", "listening");
                micBtn.classList.add("active");
                stopBtn.style.display = "inline-flex";
                break;
            case "idle":
                setStatus("Click microphone to speak", "");
                micBtn.classList.remove("active");
                micRipple.style.transform = "scale(1)";
                stopBtn.style.display = "none";
                break;
        }}
    }}

    function setStatus(text, badgeClass) {{
        statusLabel.textContent = text;
        statusBadge.className = "status-badge " + (badgeClass || "");
    }}

    // Display Grounded Answer & Citations
    function displayAnswer(data) {{
        answerContainer.style.display = "block";
        answerBody.textContent = data.answer;
        latencyBadge.textContent = `${{data.latency_ms}} ms • ${{data.citations ? data.citations.length : 0}} verified citations`;

        // Render citation cards
        citationsList.innerHTML = "";
        if (data.citations && data.citations.length > 0) {{
            data.citations.forEach(cit => {{
                const card = document.createElement("div");
                card.className = "citation-card";
                card.innerHTML = `
                    <div class="cit-head">
                        <span class="cit-badge">${{cit.source_id}}</span>
                        <span class="cit-doc">${{cit.document_name}}</span>
                        <span class="cit-page">Page ${{cit.page_number}}</span>
                        <span class="cit-match">${{(cit.similarity * 100).toFixed(1)}}% Match</span>
                    </div>
                    <div class="cit-snippet">${{cit.snippet}}</div>
                `;
                citationsList.appendChild(card);
            }});
        }} else if (!data.has_evidence) {{
            const noEv = document.createElement("div");
            noEv.style.color = "#94A3B8";
            noEv.style.fontSize = "0.88rem";
            noEv.textContent = "ℹ️ Abstention: No matching passage found in indexed technical documents.";
            citationsList.appendChild(noEv);
        }}

        // Scroll answer into view smoothly
        answerContainer.scrollIntoView({{ behavior: "smooth", block: "nearest" }});
    }}

    // Play Synthesized Audio Response
    function playAudioResponse(audioB64, compat) {{
        if (currentAudio) {{
            currentAudio.pause();
            currentAudio = null;
        }}

        audioPlayerBar.style.display = "flex";
        speakingWave.style.display = "flex";
        isAudioPlaying = true;
        setStatus("PlantSathi Speaking Answer...", "speaking");

        if (compat && !compat.is_fully_compatible) {{
            ttsNotice.style.display = "block";
            ttsNotice.textContent = "ℹ️ TTS Voice Notice: " + compat.warning;
        }} else {{
            ttsNotice.style.display = "none";
        }}

        currentAudio = new Audio("data:audio/wav;base64," + audioB64);
        currentAudio.onended = function() {{
            isAudioPlaying = false;
            speakingWave.style.display = "none";
            setStatus("Ready for next question", "");

            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{ action: "tts_playback_finished" }}));
            }}
        }};

        currentAudio.play().catch(e => console.log("Audio autoplay prevented:", e));
    }}

    // Web Audio Recording & 16kHz PCM Streamer
    async function startCapture() {{
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {{
            alert("Microphone capture is not supported in this browser. Please use Chrome, Edge, or Firefox.");
            return;
        }}

        try {{
            mediaStream = await navigator.mediaDevices.getUserMedia({{
                audio: {{
                    channelCount: 1,
                    sampleRate: 16000,
                    echoCancellation: true,
                    noiseSuppression: true
                }}
            }});

            audioContext = new (window.AudioContext || window.webkitAudioContext)({{ sampleRate: 16000 }});
            const source = audioContext.createMediaStreamSource(mediaStream);

            // Buffer size 4096 at 16kHz is ~256ms per audio chunk
            audioProcessor = audioContext.createScriptProcessor(4096, 1, 1);
            source.connect(audioProcessor);
            audioProcessor.connect(audioContext.destination);

            audioProcessor.onaudioprocess = function(e) {{
                if (!isListening || isAudioPlaying) return;

                const inputData = e.inputBuffer.getChannelData(0);
                // Convert float32 [-1.0, 1.0] to 16-bit PCM integer bytes
                const pcm16 = new Int16Array(inputData.length);
                let sumSquare = 0;
                for (let i = 0; i < inputData.length; i++) {{
                    const s = Math.max(-1, Math.min(1, inputData[i]));
                    pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                    sumSquare += s * s;
                }}

                // Visual ripple from local volume
                const rms = Math.sqrt(sumSquare / inputData.length);
                const scale = Math.min(2.0, 1.0 + rms * 10);
                micRipple.style.transform = `scale(${{scale}})`;

                if (ws && ws.readyState === WebSocket.OPEN) {{
                    ws.send(pcm16.buffer);
                }}
            }};

            isListening = true;
            recordingStartTime = Date.now();
            timerInterval = setInterval(updateTimer, 500);

            // Notify server to start session
            if (ws && ws.readyState === WebSocket.OPEN) {{
                ws.send(JSON.stringify({{
                    action: "start",
                    language: spokenLang.value,
                    response_language: responseLang.value,
                    auto_submit: autoSubmitToggle.checked,
                    auto_speak: autoSpeakToggle.checked,
                    continuous_mode: continuousToggle.checked,
                    doc_scope: docScope.value
                }}));
            }}

        }} catch(err) {{
            console.error("Microphone access error:", err);
            alert("Microphone permission was denied or device not found: " + err.message);
            stopCapture();
        }}
    }}

    function stopCapture() {{
        isListening = false;
        clearInterval(timerInterval);
        timerLabel.textContent = "";

        if (mediaStream) {{
            mediaStream.getTracks().forEach(t => t.stop());
            mediaStream = null;
        }}
        if (audioProcessor) {{
            audioProcessor.disconnect();
            audioProcessor = null;
        }}
        if (audioContext && audioContext.state !== "closed") {{
            audioContext.close();
            audioContext = null;
        }}

        micBtn.classList.remove("active");
        micRipple.style.transform = "scale(1)";
        stopBtn.style.display = "none";

        if (ws && ws.readyState === WebSocket.OPEN) {{
            ws.send(JSON.stringify({{ action: "stop" }}));
        }}
    }}

    function updateTimer() {{
        if (!isListening) return;
        const elapsed = Math.floor((Date.now() - recordingStartTime) / 1000);
        const m = Math.floor(elapsed / 60);
        const s = elapsed % 60;
        timerLabel.textContent = `(${{m < 10 ? '0' : ''}}${{m}}:${{s < 10 ? '0' : ''}}${{s}})`;
    }}

    // Event Listeners
    micBtn.addEventListener("click", () => {{
        if (isListening) {{
            stopCapture();
        }} else {{
            startCapture();
        }}
    }});

    stopBtn.addEventListener("click", stopCapture);

    askBtn.addEventListener("click", () => {{
        const textToAsk = finalizedText.trim();
        if (!textToAsk) return;

        if (isListening) stopCapture();
        setStatus("Submitting to knowledge base...", "processing");

        if (ws && ws.readyState === WebSocket.OPEN) {{
            ws.send(JSON.stringify({{
                action: "submit_query",
                query: textToAsk,
                response_language: responseLang.value,
                doc_scope: docScope.value,
                auto_speak: autoSpeakToggle.checked
            }}));
        }}
    }});

    editBtn.addEventListener("click", () => {{
        const edited = prompt("Edit your technical inquiry before submitting:", finalizedText);
        if (edited !== null && edited.trim()) {{
            finalizedText = edited.trim();
            transcriptText.textContent = finalizedText;
        }}
    }});

    resetBtn.addEventListener("click", () => {{
        stopCapture();
        if (currentAudio) currentAudio.pause();
        finalizedText = "";
        transcriptText.textContent = "";
        placeholder.style.display = "inline";
        interimDot.style.display = "none";
        askBtn.style.display = "none";
        editBtn.style.display = "none";
        answerContainer.style.display = "none";
        setStatus("Click microphone to speak", "");

        if (ws && ws.readyState === WebSocket.OPEN) {{
            ws.send(JSON.stringify({{ action: "reset" }}));
        }}
    }});

    replayAudioBtn.addEventListener("click", () => {{
        if (currentAudio) {{
            currentAudio.currentTime = 0;
            currentAudio.play();
            speakingWave.style.display = "flex";
        }}
    }});

    stopAudioBtn.addEventListener("click", () => {{
        if (currentAudio) {{
            currentAudio.pause();
            currentAudio.currentTime = 0;
            speakingWave.style.display = "none";
            setStatus("Ready for next question", "");
        }}
    }});

    // Initialize Connection on page load
    connectWebSocket();
}})();
</script>
</body>
</html>
"""
    return html_content
