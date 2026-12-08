(function () {
  const root = document.getElementById("sim-stage");
  const note = document.getElementById("sim-note");
  const envSelect = document.getElementById("sim-env");
  const playButton = document.getElementById("sim-play");
  if (!root || !window.CFR_TRACES) {
    if (note) {
      note.textContent =
        "The interactive view did not load. Try refreshing the page.";
    }
    return;
  }

  const data = window.CFR_TRACES;
  const keys = Object.keys(data.scenarios);
  let envKey = keys[0];
  let playing = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let elapsed = playing ? 0 : 2800;
  let last = performance.now();

  function scenario() {
    return data.scenarios[envKey];
  }

  function horizon(item) {
    let end = 0;
    item.policies.forEach(function (policy) {
      end = Math.max(end, policy.tAmbulance);
      policy.responders.forEach(function (person) {
        if (person.arrive != null) end = Math.max(end, person.arrive);
      });
    });
    return end + 0.5;
  }

  function build() {
    root.innerHTML = "";
    scenario().policies.forEach(function (policy, index) {
      const panel = document.createElement("article");
      panel.className = "panel";
      panel.innerHTML =
        "<h3></h3><canvas aria-label=''></canvas><p class='stats'></p>";
      panel.querySelector("h3").textContent = policy.display;
      const canvas = panel.querySelector("canvas");
      canvas.setAttribute(
        "aria-label",
        policy.display + " alert schematic for one simulated incident"
      );
      canvas.dataset.index = String(index);
      root.appendChild(panel);
    });
  }

  function resize(canvas) {
    const width = canvas.clientWidth || 320;
    const height = Math.max(260, Math.round(width * 0.86));
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    canvas.style.height = height + "px";
    const ctx = canvas.getContext("2d");
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    return { ctx: ctx, width: width, height: height };
  }

  function drawPolicy(canvas, policy, t) {
    const view = resize(canvas);
    const ctx = view.ctx;
    const w = view.width;
    const h = view.height;
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, w, h);
    const cx = w / 2;
    const cy = h / 2 - 2;
    const scale = Math.min(w, h) * 0.38;

    function xy(x, y) {
      return [cx + x * scale, cy - y * scale];
    }

    ctx.beginPath();
    ctx.arc(cx, cy, scale, 0, Math.PI * 2);
    ctx.fillStyle = "#fbfaf7";
    ctx.fill();
    ctx.strokeStyle = "#e4dfd6";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(cx, cy, scale * 0.5, 0, Math.PI * 2);
    ctx.strokeStyle = "#eeeae3";
    ctx.stroke();

    const idle = [];
    const alerted = [];
    const accepted = [];
    policy.responders.forEach(function (person) {
      const notified = person.alerted && person.alert != null && t + 1e-9 >= person.alert;
      if (person.accepted && notified) {
        const move = person.move == null ? 0 : person.move;
        const arrive = person.arrive == null ? move : person.arrive;
        let x = person.x;
        let y = person.y;
        if (t >= arrive) {
          x = 0;
          y = 0;
        } else if (t >= move && arrive > move) {
          const progress = Math.min(1, Math.max(0, (t - move) / (arrive - move)));
          x = (1 - progress) * person.x;
          y = (1 - progress) * person.y;
        }
        accepted.push({ x: x, y: y, homeX: person.x, homeY: person.y });
      } else if (notified) {
        alerted.push([person.x, person.y]);
      } else {
        idle.push([person.x, person.y]);
      }
    });

    ctx.strokeStyle = "rgba(31, 107, 74, 0.28)";
    ctx.lineWidth = 1;
    accepted.forEach(function (person) {
      const home = xy(person.homeX, person.homeY);
      const here = xy(person.x, person.y);
      ctx.beginPath();
      ctx.moveTo(home[0], home[1]);
      ctx.lineTo(here[0], here[1]);
      ctx.stroke();
    });

    function dots(points, color, radius) {
      points.forEach(function (point) {
        const p = xy(point[0], point[1]);
        ctx.beginPath();
        ctx.arc(p[0], p[1], radius + 1.4, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(p[0], p[1], radius, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
      });
    }
    dots(idle, "#c5ced6", 3.6);
    dots(alerted, "#c56a32", 4.2);
    accepted.forEach(function (person) {
      dots([[person.x, person.y]], "#1f6b4a", 4.6);
    });

    const ambT = policy.tAmbulance;
    let ax = 0;
    let ay = 0;
    if (t < ambT) {
      const progress = ambT <= 0 ? 1 : Math.min(1, t / ambT);
      ax = (1 - progress) * policy.ambulance.x;
      ay = (1 - progress) * policy.ambulance.y;
    }
    const amb = xy(ax, ay);
    const ambHome = xy(policy.ambulance.x, policy.ambulance.y);
    ctx.strokeStyle = "rgba(142, 47, 47, 0.28)";
    ctx.beginPath();
    ctx.moveTo(ambHome[0], ambHome[1]);
    ctx.lineTo(amb[0], amb[1]);
    ctx.stroke();
    ctx.fillStyle = "#8e2f2f";
    ctx.fillRect(amb[0] - 4, amb[1] - 4, 8, 8);

    const origin = xy(0, 0);
    ctx.beginPath();
    ctx.arc(origin[0], origin[1], 8, 0, Math.PI * 2);
    ctx.strokeStyle = "#1f3b5c";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(origin[0], origin[1], 3.2, 0, Math.PI * 2);
    ctx.fillStyle = "#1f3b5c";
    ctx.fill();

    const source =
      policy.firstSource === "responder"
        ? "volunteer"
        : policy.firstSource === "ambulance"
          ? "ambulance"
          : policy.firstSource;
    const stats = canvas.parentElement.querySelector(".stats");
    stats.textContent =
      "t = " +
      t.toFixed(1) +
      " min - first " +
      policy.tFirst.toFixed(1) +
      " min (" +
      source +
      ") - alerted " +
      policy.alerted +
      " - accepted " +
      policy.accepted;
  }

  function frame(now) {
    if (playing) elapsed += now - last;
    last = now;
    const item = scenario();
    const end = horizon(item);
    const duration = 9000;
    const t = ((elapsed % duration) / duration) * end;
    root.querySelectorAll("canvas").forEach(function (canvas) {
      const policy = item.policies[Number(canvas.dataset.index)];
      drawPolicy(canvas, policy, t);
    });
    requestAnimationFrame(frame);
  }

  envSelect.innerHTML = "";
  keys.forEach(function (key) {
    const item = data.scenarios[key];
    const option = document.createElement("option");
    option.value = key;
    option.textContent =
      item.environment[0].toUpperCase() +
      item.environment.slice(1) +
      " - " +
      item.responders +
      " responders";
    envSelect.appendChild(option);
  });
  envSelect.addEventListener("change", function () {
    envKey = envSelect.value;
    elapsed = 0;
    build();
  });
  playButton.setAttribute("aria-pressed", playing ? "true" : "false");
  playButton.textContent = playing ? "Pause" : "Play";
  playButton.addEventListener("click", function () {
    playing = !playing;
    playButton.setAttribute("aria-pressed", playing ? "true" : "false");
    playButton.textContent = playing ? "Pause" : "Play";
  });
  document.getElementById("sim-restart").addEventListener("click", function () {
    elapsed = 0;
  });

  build();
  requestAnimationFrame(frame);
})();
