(function () {
  "use strict";

  window.toolsFor = function toolsFor(audio, take, onRange) {
    if (!(audio instanceof HTMLAudioElement) || !take || !take.url) return null;
    onRange = typeof onRange === "function" ? onRange : function () {};
    var box = document.createElement("div");
    box.className = "listening-room-tools";
    box.innerHTML =
      '<style>\
      .listening-room-tools{font:13px system-ui,sans-serif;color:#222;max-width:760px;margin:.5rem 0 1rem}\
      .lr-bar{display:flex;gap:.45rem;align-items:center;flex-wrap:wrap}.lr-bar button,.lr-bar label{padding:.25rem .5rem;border:1px solid #bbb;border-radius:4px;background:#fafafa;cursor:pointer}.lr-bar input{vertical-align:middle}.lr-canvas{display:block;width:100%;height:90px;margin:.4rem 0;border:1px solid #ccc;border-radius:4px;background:#fff;cursor:crosshair}.lr-status{color:#666;margin-left:auto}.lr-words{display:flex;gap:.3rem;flex-wrap:wrap;margin-top:.35rem}.lr-words button{font-size:12px;padding:.15rem .35rem}.lr-trace{opacity:.72}</style>\
      <canvas class="lr-canvas" height="90" aria-label="Waveform; drag to select a range"></canvas>\
      <div class="lr-bar"><button type="button" data-act="play">Play</button><button type="button" data-act="slow">Slow</button>\
      <button type="button" data-act="loop">Loop: off</button><label><input type="checkbox" data-act="loud"> match loudness</label><label><input type="checkbox" data-act="plots"> green level / orange pitch (estimate)</label>\
      <span class="lr-status">loading waveform…</span></div><div class="lr-words"></div>';
    const plots = box.querySelector('[data-act="plots"]');
    plots.onchange = () => draw();
    audio.src = take.url;
    audio.preload = "metadata";
    audio.controls = true;
    audio.parentNode && audio.parentNode.insertBefore(box, audio.nextSibling);

    var canvas = box.querySelector("canvas"),
      ctx = canvas.getContext("2d");
    var status = box.querySelector(".lr-status"),
      duration = 0,
      selection = null;
    var loop = false,
      slow = false,
      source,
      gain,
      audioCtx,
      clipRms;
    function resize() {
      var r = canvas.getBoundingClientRect();
      canvas.width = Math.max(320, r.width * (devicePixelRatio || 1));
      canvas.height = 90 * (devicePixelRatio || 1);
      draw();
    }
    function x(t) {
      return duration ? (t / duration) * canvas.width : 0;
    }
    function draw() {
      var w = canvas.width,
        h = canvas.height;
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = "#edf0f4";
      ctx.fillRect(0, 0, w, h);
      if (selection) {
        ctx.fillStyle = "#c7dcff";
        ctx.fillRect(x(selection[0]), 0, x(selection[1]) - x(selection[0]), h);
      }
      if (take._peaks) {
        ctx.strokeStyle = "#3c516d";
        ctx.beginPath();
        take._peaks.forEach(function (p, i) {
          var xx = (i / take._peaks.length) * w,
            yy = (p * h) / 2;
          ctx.moveTo(xx, h / 2 - yy);
          ctx.lineTo(xx, h / 2 + yy);
        });
        ctx.stroke();
      }
      if (plots.checked && take.volume && take.volume.length)
        drawTrace(take.volume, "#3a9b72", 1);
      if (plots.checked && take.pitch && take.pitch.length)
        drawTrace(take.pitch, "#c4772c", 1);
    }
    function drawTrace(points, color, scale) {
      ctx.strokeStyle = color;
      ctx.globalAlpha = scale;
      ctx.beginPath();
      points.forEach(function (p, i) {
        if (p === null) return;
        var v = typeof p === "number" ? p : p.value || p.pitch || 0,
          xx =
            ((p.time || (i / points.length) * duration) / duration) *
            canvas.width,
          yy = canvas.height - (v > 1 ? v / 500 : v) * canvas.height;
        i && points[i - 1] !== null ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy);
      });
      ctx.stroke();
      ctx.globalAlpha = 1;
    }
    function timeAt(e) {
      var r = canvas.getBoundingClientRect();
      return Math.max(
        0,
        Math.min(duration, ((e.clientX - r.left) / r.width) * duration),
      );
    }
    var down = 0;
    canvas.addEventListener("pointerdown", function (e) {
      down = timeAt(e);
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointerup", function (e) {
      var end = timeAt(e),
        a = Math.min(down, end),
        b = Math.max(down, end);
      if (b - a < 0.04) {
        audio.currentTime = a;
        selection = null;
      } else {
        selection = [a, b];
        audio.currentTime = a;
        onRange(a, b);
      }
      draw();
    });
    box.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      var act = b.dataset.act;
      if (act === "play") {
        if (audio.paused) audio.play();
        else audio.pause();
      }
      if (act === "slow") {
        slow = !slow;
        audio.playbackRate = slow ? 0.75 : 1;
        b.textContent = slow ? "Normal" : "Slow";
      }
      if (act === "loop") {
        loop = !loop;
        b.textContent = "Loop: " + (loop ? "on" : "off");
      }
    });
    box
      .querySelector('[data-act="loud"]')
      .addEventListener("change", function () {
        if (!audioCtx) {
          audioCtx = new AudioContext();
          source = audioCtx.createMediaElementSource(audio);
          gain = audioCtx.createGain();
          source.connect(gain).connect(audioCtx.destination);
        }
        gain.gain.value =
          this.checked && clipRms ? Math.min(3, 0.12 / clipRms) : 1;
      });
    const match = box.querySelector('[data-act="loud"]');
    if (take.match) match.click();
    audio.addEventListener("timeupdate", function () {
      if (loop && selection && audio.currentTime >= selection[1])
        audio.currentTime = selection[0];
    });
    audio.addEventListener("ended", function () {
      if (loop && selection) {
        audio.currentTime = selection[0];
        audio.play();
      }
    });
    (take.words || []).forEach(function (word) {
      var b = document.createElement("button");
      b.type = "button";
      b.textContent = word.word;
      b.title = "Seek to " + word.word;
      b.onclick = function () {
        audio.currentTime = word.start;
      };
      box.querySelector(".lr-words").appendChild(b);
    });
    window.onresize = resize;
    resize();
    fetch(take.url)
      .then(function (r) {
        return r.arrayBuffer();
      })
      .then(function (data) {
        var ac = new OfflineAudioContext(1, 1, 24000);
        return ac.decodeAudioData(data);
      })
      .then(function (buffer) {
        duration = buffer.duration;
        var ch = buffer.getChannelData(0),
          n = Math.min(1800, Math.floor(ch.length / 256));
        take.pitch = [];
        take.volume = [];
        for (let i = 0; i + 1200 < ch.length; i += 600) {
          let best = 0.65,
            hz = null,
            power = 0;
          for (let j = i; j < i + 800; j += 4) power += ch[j] ** 2;
          if (power > 0.002)
            for (let lag = 80; lag <= 400; lag += 2) {
              let dot = 0,
                other = 0;
              for (let j = i; j < i + 800; j += 4) {
                dot += ch[j] * ch[j + lag];
                other += ch[j + lag] ** 2;
              }
              const corr = dot / Math.sqrt(power * other);
              if (corr > best) {
                best = corr;
                hz = 24000 / lag;
              }
            }
          take.pitch.push(hz);
          take.volume.push(Math.sqrt(power / 200));
        }
        take._peaks = [];
        clipRms = 0;
        for (var i = 0; i < n; i++) {
          var sum = 0,
            peak = 0,
            start = Math.floor((i * ch.length) / n),
            end = Math.floor(((i + 1) * ch.length) / n);
          for (var j = start; j < end; j++) {
            sum += ch[j] * ch[j];
            peak = Math.max(peak, Math.abs(ch[j]));
          }
          take._peaks.push(peak);
          clipRms += sum / Math.max(1, end - start);
        }
        clipRms = Math.sqrt(clipRms / n);
        if (match.checked && gain && clipRms)
          gain.gain.value = Math.min(3, 0.12 / clipRms);
        status.textContent = duration.toFixed(2) + " s";
        draw();
      })
      .catch(function () {
        status.textContent = "waveform unavailable";
      });
    document.onkeydown = function (e) {
      if (e.target.matches("input,textarea")) return;
      if (e.code === "Space") {
        e.preventDefault();
        audio.paused ? audio.play() : audio.pause();
      }
      if (e.key === "ArrowLeft")
        audio.currentTime = Math.max(0, audio.currentTime - 2);
      if (e.key === "ArrowRight")
        audio.currentTime = Math.min(duration, audio.currentTime + 2);
      if (e.key.toLowerCase() === "l") {
        loop = !loop;
        box.querySelector('[data-act="loop"]').textContent =
          "Loop: " + (loop ? "on" : "off");
      }
    };
    box.dispose = () => {
      if (audioCtx) audioCtx.close();
      box.remove();
    };
    return box;
  };
})();
