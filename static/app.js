let stripType = null;
let colorMode = null;
let locked = false;
let currentScreen = "welcome";

function show(id) {
    const prev = document.getElementById(currentScreen);
    const next = document.getElementById(id);

    if (prev) {
        prev.classList.remove("active");
    }

    next.classList.add("active");
    currentScreen = id;
}

function goStrip() {
    show("strip");
}

function selectStrip(type) {
    stripType = type;
    show("color");
}

function selectColor(mode) {
    colorMode = mode;
    document.getElementById("summaryText").innerText =
        `${stripType} Pic Strip • ${mode.toUpperCase()}`;
    show("ready");
}

function startBooth() {
    if (locked) return;
    locked = true;
    show("processing");

    fetch("/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            mode: stripType === 2 ? "1" : "2",
            style: colorMode
        })
    }).finally(() => {
        setTimeout(reset, 7000);
    });
}

function reset() {
    locked = false;
    stripType = null;
    colorMode = null;
    show("welcome");
}
