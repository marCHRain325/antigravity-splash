/* Antigravity Startup Splash — Standalone & QtWebEngine Dual-Mode Controller */
(function () {
  "use strict";

  var WIDESCREEN_AR_THRESHOLD = 1.35;
  var SKIP_SENTINEL = "__SPLASH_SKIP__";
  var DEFAULT_HERO_FADE_IN_MS = 1000;
  var MAX_HERO_FADE_IN_MS = 3000;

  var STANDALONE_STICKERS = [
    { file: "coding.png", label: "加班写码" },
    { file: "debug.png", label: "抓虫Debug" },
    { file: "idea.png", label: "有点子" },
    { file: "cheer.png", label: "加油" },
    { file: "done.png", label: "搞定" },
    { file: "keyboard.png", label: "狂拍键盘" },
    { file: "firefight.png", label: "救火" },
    { file: "rate_limit.png", label: "限额429" },
    { file: "heart.png", label: "比心" },
    { file: "starry.png", label: "星星眼求求" },
    { file: "twins_work.png", label: "双子，加班与打盹" },
    { file: "twins_happy.png", label: "双子-迷思与开心" },
  ];

  var STANDALONE_QUOTES = {
    light: [
      "Where logic meets starlight.",
      "Blossoms of code, guided by starlight.",
      "Weightless ideas, bright as dawn.",
    ],
    dark: [
      "Beyond gravity, coded in starlight.",
      "Drift among stars, build the extraordinary.",
      "Where quiet code lights up the cosmos.",
    ],
  };

  var STANDALONE_CAPTIONS = [
    "正在唤醒双子星...",
    "今日也要写出优雅代码",
    "引力校准中，准备起飞",
    "Debug 守护已就绪",
  ];

  var PALETTES = {
    light: {
      arcPrimary: "rgba(129, 140, 248, 0.17)",
      arcSecondary: "rgba(196, 181, 253, 0.14)",
      arcNode: "rgba(129, 140, 248, 0.56)",
      starColors: ["#A78BFA", "#818CF8", "#F472B6", "#F59E0B", "#93C5FD"],
      petalColors: [
        [249, 168, 212],
        [244, 154, 200],
        [253, 218, 236],
        [221, 201, 255],
      ],
      moteColors: [],
      meteorMoteColors: [
        [129, 140, 248],
        [244, 114, 182],
        [147, 197, 253],
        [196, 181, 253],
      ],
      sakuraColors: [
        [244, 142, 193],
        [252, 225, 240],
        [196, 181, 253],
        [249, 168, 212],
      ],
      meteorColors: [
        { head: [255, 255, 255], mid: [129, 140, 248], tail: [99, 102, 241], starHex: "#818CF8" },
        { head: [240, 249, 255], mid: [96, 165, 250], tail: [59, 130, 246], starHex: "#60A5FA" },
        { head: [255, 241, 242], mid: [244, 114, 182], tail: [236, 72, 153], starHex: "#F472B6" },
      ],
    },
    dark: {
      arcPrimary: "rgba(165, 180, 252, 0.23)",
      arcSecondary: "rgba(192, 132, 252, 0.16)",
      arcNode: "rgba(199, 210, 254, 0.72)",
      starColors: ["#BFDBFE", "#DDD6FE", "#FDE68A", "#FFFFFF", "#93C5FD"],
      petalColors: [],
      moteColors: [
        [147, 197, 253],
        [196, 181, 253],
        [224, 231, 255],
        [253, 230, 138],
      ],
      meteorMoteColors: [
        [147, 197, 253],
        [196, 181, 253],
        [224, 231, 255],
        [253, 230, 138],
      ],
      sakuraColors: [
        [245, 184, 225],
        [196, 181, 253],
        [186, 230, 253],
        [248, 250, 252],
      ],
      meteorColors: [
        { head: [255, 255, 255], mid: [147, 197, 253], tail: [96, 165, 250], starHex: "#FFFFFF" },
        { head: [245, 243, 255], mid: [221, 214, 254], tail: [167, 139, 250], starHex: "#F5F3FF" },
        { head: [255, 255, 255], mid: [224, 231, 255], tail: [129, 140, 248], starHex: "#FFFFFF" },
      ],
    },
  };

  var state = {
    theme: "light",
    animationPreset: "starlight",
    subtitleEffect: "fade_up",
    heroFadeInMs: DEFAULT_HERO_FADE_IN_MS,
    brandTitle: "Antigravity",
    subtitleFull: "",
    subtitleChars: [],
    subtitleCustomized: false,
    subtitleLivePreview: false,
    defaultSubtitle: "",
    lastTypewriterCount: -1,
    stickerEnabled: true,
    stickerLabel: "",
    stickerCaption: "",
    drawerOpen: false,
    toastTimer: 0,
    standalone: false,
    preview: false,
    initialized: false,
    playing: false,
    skipped: false,
    heroUrl: "",
    logoUrl: "",
    stickerUrl: "",
    heroToken: 0,
    logoToken: 0,
    stickerToken: 0,
    animStartMs: 0,
    subtitleAnimStartMs: 0,
    rafId: 0,
    width: 0,
    height: 0,
    dpr: 1,
    scale: 1,
    petals: [],
    motes: [],
    stars: [],
    meteors: [],
    moteSprites: [],
  };

  var dom = {};

  function cacheDom() {
    dom.html = document.documentElement;
    dom.body = document.body;
    dom.root = document.getElementById("splash-root");
    dom.heroLayer = document.getElementById("hero-layer");
    dom.heroImg = document.getElementById("hero-img");
    dom.canvas = document.getElementById("fx-canvas");
    dom.logoImg = document.getElementById("brand-logo");
    dom.logoFallback = document.getElementById("brand-logo-fallback");
    dom.title = document.getElementById("brand-title");
    dom.subtitle = document.getElementById("brand-subtitle");
    dom.subtitleText = document.getElementById("subtitle-text");
    dom.subtitleCursor = document.getElementById("subtitle-cursor");
    dom.stickerPill = document.getElementById("sticker-pill");
    dom.stickerImg = document.getElementById("sticker-img");
    dom.stickerTag = document.getElementById("sticker-tag");
    dom.stickerCaption = document.getElementById("sticker-caption");
    dom.toolbar = document.getElementById("standalone-toolbar");
    dom.btnTheme = document.getElementById("btn-theme");
    dom.btnReplay = document.getElementById("btn-replay");
    dom.btnCustomize = document.getElementById("btn-customize");
    dom.drawer = document.getElementById("customizer-drawer");
    dom.btnCloseDrawer = document.getElementById("btn-close-drawer");
    dom.inputBrandTitle = document.getElementById("input-brand-title");
    dom.inputSubtitle = document.getElementById("input-subtitle");
    dom.presetBtns = document.querySelectorAll("#customizer-drawer [data-animation]");
    dom.effectBtns = document.querySelectorAll("#customizer-drawer [data-subtitle-effect]");
    dom.themeChoiceBtns = document.querySelectorAll("#customizer-drawer [data-theme-choice]");
    dom.toggleSticker = document.getElementById("toggle-sticker");
    dom.inputHeroFadeIn = document.getElementById("input-hero-fade-in");
    dom.heroFadeInValue = document.getElementById("hero-fade-in-value");
    dom.btnApplyReplay = document.getElementById("btn-apply-replay");
    dom.btnExportConfig = document.getElementById("btn-export-config");
    dom.toast = document.getElementById("customizer-toast");
  }

  function mulberry32(seed) {
    var a = seed >>> 0;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function randRange(rng, min, max) {
    return min + rng() * (max - min);
  }

  function pickRandom(list) {
    return list[Math.floor(Math.random() * list.length)];
  }

  function clamp01(v) {
    return v <= 0 ? 0 : v >= 1 ? 1 : v;
  }

  function easeOutCubic(t) {
    var u = 1 - clamp01(t);
    return 1 - u * u * u;
  }

  function normalizeAnimationPreset(value) {
    if (value === "meteor" || value === "sakura" || value === "minimal" || value === "starlight") {
      return value;
    }
    return "starlight";
  }

  function normalizeSubtitleEffect(value) {
    if (value === "typewriter" || value === "shimmer" || value === "fade_up") {
      return value;
    }
    return "fade_up";
  }

  function normalizeHeroFadeInMs(value) {
    if (value === undefined || value === null || value === "" || typeof value === "boolean") {
      return DEFAULT_HERO_FADE_IN_MS;
    }
    var num = Number(value);
    if (!isFinite(num)) {
      return DEFAULT_HERO_FADE_IN_MS;
    }
    return Math.max(0, Math.min(MAX_HERO_FADE_IN_MS, Math.round(num)));
  }

  function formatSecondsText(ms) {
    return (ms / 1000).toFixed(1) + " 秒";
  }

  function splitCodePoints(text) {
    var chars = [];
    var i = 0;
    while (i < text.length) {
      var code = text.charCodeAt(i);
      if (code >= 0xd800 && code <= 0xdbff && i + 1 < text.length) {
        var next = text.charCodeAt(i + 1);
        if (next >= 0xdc00 && next <= 0xdfff) {
          chars.push(text.slice(i, i + 2));
          i += 2;
          continue;
        }
      }
      chars.push(text.charAt(i));
      i += 1;
    }
    return chars;
  }

  function rgbaArr(rgb, alpha) {
    return "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + "," + alpha.toFixed(3) + ")";
  }

  function sampleXY(rng, avoidFace) {
    for (var i = 0; i < 8; i++) {
      var x = rng() < 0.64 ? randRange(rng, 0.02, 0.49) : randRange(rng, 0.49, 0.98);
      var y = randRange(rng, 0.04, 0.96);
      if (!avoidFace || !(x >= 0.56 && x <= 0.87 && y >= 0.16 && y <= 0.56)) {
        return { x: x, y: y };
      }
    }
    return { x: randRange(rng, 0.03, 0.46), y: randRange(rng, 0.06, 0.94) };
  }

  function hexToRgba(hex, alpha) {
    var clean = hex.replace("#", "");
    var r = parseInt(clean.slice(0, 2), 16);
    var g = parseInt(clean.slice(2, 4), 16);
    var b = parseInt(clean.slice(4, 6), 16);
    return "rgba(" + r + "," + g + "," + b + "," + alpha.toFixed(3) + ")";
  }

  function buildMoteSprite(rgb, sizePx) {
    var off = document.createElement("canvas");
    off.width = sizePx;
    off.height = sizePx;
    var c = off.getContext("2d");
    var r = sizePx / 2;
    var grad = c.createRadialGradient(r, r, 0, r, r, r);
    grad.addColorStop(0.0, "rgba(255,255,255,0.92)");
    grad.addColorStop(0.24, "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + ",0.62)");
    grad.addColorStop(0.62, "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + ",0.22)");
    grad.addColorStop(1.0, "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + ",0)");
    c.fillStyle = grad;
    c.fillRect(0, 0, sizePx, sizePx);
    return off;
  }

  function initMeteors() {
    var rng = mulberry32(202602);
    // Curated open-sky lanes clear of hero face/ear/hairpin and brand block across all phases.
    var lanes = [
      { sx: 0.45, sy: 0.04, period: 2.4, activeDur: 1.45, phase: 1.95, colorIdx: 0 },
      { sx: 0.36, sy: 0.02, period: 2.8, activeDur: 1.35, phase: 2.05, colorIdx: 1 },
      { sx: 0.46, sy: 0.62, period: 3.1, activeDur: 1.5, phase: 2.6, colorIdx: 2 },
      { sx: 0.24, sy: 0.04, period: 2.6, activeDur: 1.3, phase: 0.6, colorIdx: 1 },
      { sx: 0.38, sy: 0.71, period: 3.4, activeDur: 1.4, phase: 2.25, colorIdx: 0 },
      { sx: 0.32, sy: 0.68, period: 2.9, activeDur: 1.3, phase: 0.95, colorIdx: 2 },
    ];
    state.meteors = [];
    for (var i = 0; i < lanes.length; i++) {
      var ln = lanes[i];
      state.meteors.push({
        startX: ln.sx + randRange(rng, -0.015, 0.015),
        startY: ln.sy + randRange(rng, -0.01, 0.01),
        angleDeg: 32.0 + randRange(rng, -2.5, 2.5),
        travelFrac: randRange(rng, 0.26, 0.36),
        tailLength: randRange(rng, 165, 255),
        width: randRange(rng, 2.1, 3.1),
        period: ln.period,
        activeDur: ln.activeDur,
        phase: ln.phase,
        colorIdx: ln.colorIdx,
        alpha: randRange(rng, 0.84, 0.98),
      });
    }
  }

  function initParticles(theme, preset) {
    var activePreset = normalizeAnimationPreset(preset || state.animationPreset);
    var pal = PALETTES[theme] || PALETTES.light;
    state.petals = [];
    state.motes = [];
    state.stars = [];
    state.meteors = [];
    state.moteSprites = [];

    if (activePreset === "minimal") {
      return;
    }

    var rng = mulberry32(2026);
    var i, pp, mp, sp, spritePx, s;

    if (activePreset === "sakura") {
      var layerSpecs = [
        { layer: 0, count: 14, minSize: 9.0, maxSize: 14.0, minSpeed: 0.011, maxSpeed: 0.022, minDrift: 10, maxDrift: 22, minAlpha: 0.44, maxAlpha: 0.68, avoidFace: false },
        { layer: 1, count: 22, minSize: 16.0, maxSize: 26.0, minSpeed: 0.02, maxSpeed: 0.044, minDrift: 20, maxDrift: 48, minAlpha: 0.68, maxAlpha: 0.92, avoidFace: true },
        { layer: 2, count: 8, minSize: 32.0, maxSize: 48.0, minSpeed: 0.032, maxSpeed: 0.056, minDrift: 34, maxDrift: 62, minAlpha: 0.38, maxAlpha: 0.56, avoidFace: true },
      ];
      for (var li = 0; li < layerSpecs.length; li++) {
        var spec = layerSpecs[li];
        for (i = 0; i < spec.count; i++) {
          pp = sampleXY(rng, spec.avoidFace);
          state.petals.push({
            x0: pp.x,
            y0: pp.y,
            size: randRange(rng, spec.minSize, spec.maxSize),
            speedY: randRange(rng, spec.minSpeed, spec.maxSpeed),
            driftAmp: randRange(rng, spec.minDrift, spec.maxDrift),
            driftFreq: randRange(rng, 0.55, 1.35),
            phase: randRange(rng, 0, Math.PI * 2),
            rotDeg: randRange(rng, 0, 360),
            rotSpeed: randRange(rng, -42, 42),
            colorIdx: Math.floor(rng() * pal.sakuraColors.length),
            alpha: randRange(rng, spec.minAlpha, spec.maxAlpha),
            aspect: randRange(rng, 0.62, 0.84),
            layer: spec.layer,
          });
        }
      }
      for (var sk = 0; sk < 12; sk++) {
        sp = sampleXY(rng, true);
        state.stars.push({
          x: sp.x,
          y: sp.y,
          radius: randRange(rng, 3.8, 8.2),
          twinkleFreq: randRange(rng, 1.3, 2.8),
          phase: randRange(rng, 0, Math.PI * 2),
          colorIdx: Math.floor(rng() * pal.starColors.length),
          baseAlpha: randRange(rng, 0.42, 0.82),
          rotDeg: randRange(rng, -8, 8),
        });
      }
      return;
    }

    if (activePreset === "meteor") {
      spritePx = Math.max(24, Math.round(32 * state.dpr));
      for (s = 0; s < pal.meteorMoteColors.length; s++) {
        state.moteSprites.push(buildMoteSprite(pal.meteorMoteColors[s], spritePx));
      }
      var meteorMoteCount = theme === "dark" ? 26 : 18;
      for (i = 0; i < meteorMoteCount; i++) {
        mp = sampleXY(rng, false);
        state.motes.push({
          x0: mp.x,
          y0: mp.y,
          radius: randRange(rng, 1.8, 6.4),
          speedY: randRange(rng, 0.006, 0.02),
          driftX: randRange(rng, -0.007, 0.007),
          driftFreq: randRange(rng, 0.4, 1.0),
          phase: randRange(rng, 0, Math.PI * 2),
          twinkleFreq: randRange(rng, 1.2, 2.6),
          colorIdx: Math.floor(rng() * pal.meteorMoteColors.length),
          alpha: randRange(rng, 0.28, theme === "dark" ? 0.72 : 0.56),
        });
      }
      for (var mk = 0; mk < 11; mk++) {
        sp = sampleXY(rng, true);
        state.stars.push({
          x: sp.x,
          y: sp.y,
          radius: randRange(rng, 4.2, 10.6),
          twinkleFreq: randRange(rng, 1.5, 3.2),
          phase: randRange(rng, 0, Math.PI * 2),
          colorIdx: Math.floor(rng() * pal.starColors.length),
          baseAlpha: randRange(rng, 0.5, 0.92),
          rotDeg: randRange(rng, -8, 8),
        });
      }
      initMeteors();
      return;
    }

    // Default "starlight" classic particles.
    if (theme === "light") {
      for (i = 0; i < 26; i++) {
        pp = sampleXY(rng, true);
        state.petals.push({
          x0: pp.x,
          y0: pp.y,
          size: randRange(rng, 12, 24),
          speedY: randRange(rng, 0.018, 0.044),
          driftAmp: randRange(rng, 18, 46),
          driftFreq: randRange(rng, 0.65, 1.35),
          phase: randRange(rng, 0, Math.PI * 2),
          rotDeg: randRange(rng, 0, 360),
          rotSpeed: randRange(rng, -34, 34),
          colorIdx: Math.floor(rng() * pal.petalColors.length),
          alpha: randRange(rng, 0.56, 0.88),
          aspect: randRange(rng, 0.62, 0.82),
          layer: 1,
        });
      }
    } else {
      spritePx = Math.max(24, Math.round(32 * state.dpr));
      for (s = 0; s < pal.moteColors.length; s++) {
        state.moteSprites.push(buildMoteSprite(pal.moteColors[s], spritePx));
      }
      for (var m = 0; m < 46; m++) {
        mp = sampleXY(rng, false);
        state.motes.push({
          x0: mp.x,
          y0: mp.y,
          radius: randRange(rng, 2.0, 7.6),
          speedY: randRange(rng, 0.008, 0.026),
          driftX: randRange(rng, -0.008, 0.008),
          driftFreq: randRange(rng, 0.4, 1.1),
          phase: randRange(rng, 0, Math.PI * 2),
          twinkleFreq: randRange(rng, 1.2, 2.8),
          colorIdx: Math.floor(rng() * pal.moteColors.length),
          alpha: randRange(rng, 0.28, 0.84),
        });
      }
    }

    var starCount = theme === "dark" ? 20 : 18;
    for (var k = 0; k < starCount; k++) {
      sp = sampleXY(rng, true);
      state.stars.push({
        x: sp.x,
        y: sp.y,
        radius: randRange(rng, 4.5, 11.5),
        twinkleFreq: randRange(rng, 1.5, 3.2),
        phase: randRange(rng, 0, Math.PI * 2),
        colorIdx: Math.floor(rng() * pal.starColors.length),
        baseAlpha: randRange(rng, 0.48, 0.94),
        rotDeg: randRange(rng, -8, 8),
      });
    }
  }

  function resizeCanvas() {
    if (!dom.canvas) return;
    var w = Math.max(1, window.innerWidth || document.documentElement.clientWidth || 1920);
    var h = Math.max(1, window.innerHeight || document.documentElement.clientHeight || 1080);
    var dpr = Math.max(1, Math.min(window.devicePixelRatio || 1, 2.5));
    state.width = w;
    state.height = h;
    state.dpr = dpr;
    state.scale = Math.max(0.55, Math.min(w / 1920, h / 1080));
    dom.canvas.width = Math.round(w * dpr);
    dom.canvas.height = Math.round(h * dpr);
    dom.canvas.style.width = w + "px";
    dom.canvas.style.height = h + "px";
  }

  function traceFourPointStar(ctx, radius, innerRatio) {
    var inner = radius * (innerRatio || 0.22);
    ctx.beginPath();
    ctx.moveTo(0, -radius);
    ctx.quadraticCurveTo(inner * 0.45, -inner * 0.45, radius, 0);
    ctx.quadraticCurveTo(inner * 0.45, inner * 0.45, 0, radius);
    ctx.quadraticCurveTo(-inner * 0.45, inner * 0.45, -radius, 0);
    ctx.quadraticCurveTo(-inner * 0.45, -inner * 0.45, 0, -radius);
    ctx.closePath();
  }

  function traceSakuraPetal(ctx) {
    ctx.beginPath();
    ctx.moveTo(0, 0.46);
    ctx.bezierCurveTo(0.5, 0.18, 0.46, -0.36, 0.125, -0.54);
    ctx.quadraticCurveTo(0, -0.38, -0.125, -0.54);
    ctx.bezierCurveTo(-0.46, -0.36, -0.5, 0.18, 0, 0.46);
    ctx.closePath();
  }

  function drawStar(ctx, x, y, radius, colorHex, alpha, rotDeg) {
    if (alpha <= 0.01 || radius <= 0.5) return;
    ctx.save();
    ctx.translate(x, y);
    if (rotDeg) {
      ctx.rotate((rotDeg * Math.PI) / 180);
    }

    var glowR = radius * 1.95;
    var glow = ctx.createRadialGradient(0, 0, 0, 0, 0, glowR);
    glow.addColorStop(0.0, hexToRgba(colorHex, alpha * 0.5));
    glow.addColorStop(1.0, hexToRgba(colorHex, 0));
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(0, 0, glowR, 0, Math.PI * 2);
    ctx.fill();

    traceFourPointStar(ctx, radius, 0.22);
    ctx.fillStyle = hexToRgba(colorHex, alpha);
    ctx.fill();

    traceFourPointStar(ctx, radius * 0.45, 0.22);
    ctx.fillStyle = "rgba(255,255,255," + (alpha * 0.85).toFixed(3) + ")";
    ctx.fill();

    ctx.restore();
  }

  function drawOrbitalArcs(ctx, t, pal) {
    if (state.animationPreset === "minimal") return;

    var w = state.width;
    var h = state.height;
    var s = state.scale;
    var isDark = state.theme === "dark";
    var arcAlpha = state.animationPreset === "sakura" ? 0.5 : 1.0;

    var arcs = [
      {
        cx: w * 0.52,
        cy: h * 0.56,
        rx: w * 0.54,
        ry: h * 0.24,
        rot: (-15.5 + Math.sin(t * 0.28) * 1.4) * (Math.PI / 180),
        color: pal.arcPrimary,
        speed: 0.35,
        angle0: 1.85,
        showNode: true,
      },
      {
        cx: w * 0.44,
        cy: h * 0.44,
        rx: w * 0.62,
        ry: h * 0.31,
        rot: (11.0 + Math.cos(t * 0.22) * 1.1) * (Math.PI / 180),
        color: pal.arcSecondary,
        speed: -0.24,
        angle0: 4.1,
        showNode: isDark,
      },
    ];

    for (var i = 0; i < arcs.length; i++) {
      var a = arcs[i];
      ctx.save();
      ctx.globalAlpha = arcAlpha;
      ctx.translate(a.cx, a.cy);
      ctx.rotate(a.rot);
      ctx.strokeStyle = a.color;
      ctx.lineWidth = Math.max(0.8, 1.2 * s);
      ctx.beginPath();
      ctx.ellipse(0, 0, a.rx, a.ry, 0, 0, Math.PI * 2);
      ctx.stroke();

      if (a.showNode) {
        var ang = t * a.speed + a.angle0;
        var nx = a.rx * Math.cos(ang);
        var ny = a.ry * Math.sin(ang);
        var nr = 6.5 * s;
        var g = ctx.createRadialGradient(nx, ny, 0, nx, ny, nr);
        g.addColorStop(0.0, "rgba(255,255,255," + (isDark ? "0.90" : "0.72") + ")");
        g.addColorStop(0.35, pal.arcNode);
        g.addColorStop(1.0, "rgba(165,180,252,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(nx, ny, nr, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }

  function drawSinglePetal(ctx, p, t, fadeIn, paletteList) {
    var w = state.width;
    var h = state.height;
    var s = state.scale;
    var px = p.x0 * w + Math.sin(t * p.driftFreq + p.phase) * p.driftAmp * s;
    var py = (((p.y0 + t * p.speedY) % 1.14) - 0.07) * h;
    var rot = ((p.rotDeg + t * p.rotSpeed) * Math.PI) / 180;
    var flip = Math.max(0.34, 0.52 + 0.48 * Math.cos(t * 1.6 + p.phase));
    var rgb = paletteList[p.colorIdx % paletteList.length];
    var alpha = p.alpha * fadeIn;

    ctx.save();
    ctx.translate(px, py);
    ctx.rotate(rot);
    var sx = (p.size * s * p.aspect) / 0.7;
    var sy = p.size * s * flip;

    if (p.layer === 2) {
      ctx.save();
      ctx.scale(sx * 1.28, sy * 1.28);
      traceSakuraPetal(ctx);
      ctx.fillStyle = rgbaArr(rgb, alpha * 0.28);
      ctx.fill();
      ctx.restore();
    }

    ctx.scale(sx, sy);
    traceSakuraPetal(ctx);
    ctx.fillStyle = rgbaArr(rgb, alpha);
    ctx.fill();
    var strokeAlpha = alpha * (p.layer === 0 ? 0.28 : p.layer === 2 ? 0.36 : 0.55);
    ctx.strokeStyle = "rgba(255,255,255," + strokeAlpha.toFixed(3) + ")";
    ctx.lineWidth = 0.06;
    ctx.stroke();
    ctx.restore();
  }

  function drawMotes(ctx, t, fadeIn) {
    var w = state.width;
    var h = state.height;
    var s = state.scale;
    for (var m = 0; m < state.motes.length; m++) {
      var mt = state.motes[m];
      var mx =
        ((((mt.x0 + t * mt.driftX + Math.sin(t * mt.driftFreq + mt.phase) * 0.012) % 1.04) +
          1.04) %
          1.04 -
          0.02) *
        w;
      var my = ((((mt.y0 - t * mt.speedY) % 1.08) + 1.08) % 1.08 - 0.04) * h;
      var tw = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(t * mt.twinkleFreq + mt.phase));
      var d = mt.radius * 2.2 * s * (0.85 + 0.25 * tw);
      var sprite = state.moteSprites[mt.colorIdx];
      if (sprite) {
        ctx.save();
        ctx.globalAlpha = mt.alpha * tw * fadeIn;
        ctx.drawImage(sprite, mx - d * 0.5, my - d * 0.5, d, d);
        ctx.restore();
      }
    }
  }

  function drawStars(ctx, t, fadeIn, pal) {
    var w = state.width;
    var h = state.height;
    var s = state.scale;
    for (var k = 0; k < state.stars.length; k++) {
      var st = state.stars[k];
      var stw = 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * st.twinkleFreq + st.phase));
      var sAlpha = st.baseAlpha * stw * fadeIn;
      var sRadius = st.radius * s * (0.78 + 0.26 * stw);
      drawStar(ctx, st.x * w, st.y * h, sRadius, pal.starColors[st.colorIdx], sAlpha, st.rotDeg);
    }
  }

  function drawMeteors(ctx, t, fadeIn, pal) {
    if (!state.meteors.length) return;
    var w = state.width;
    var h = state.height;
    var s = state.scale;
    var isDark = state.theme === "dark";

    for (var i = 0; i < state.meteors.length; i++) {
      var mt = state.meteors[i];
      var cycleT = (t + mt.phase) % mt.period;
      if (cycleT > mt.activeDur) continue;
      var p = cycleT / mt.activeDur;
      var env = 1;
      if (p < 0.16) {
        env = easeOutCubic(p / 0.16);
      } else if (p > 0.7) {
        env = easeOutCubic((1 - p) / 0.3);
      }
      var alpha = mt.alpha * env * fadeIn;
      if (alpha <= 0.01) continue;

      var rad = (mt.angleDeg * Math.PI) / 180;
      var dx = -Math.cos(rad);
      var dy = Math.sin(rad);
      var travel = mt.travelFrac * w * p;
      var hx = mt.startX * w + dx * travel;
      var hy = mt.startY * h + dy * travel;

      var tailLen = mt.tailLength * s * (0.55 + 0.45 * Math.min(1, p / 0.28));
      var tx = hx - dx * tailLen;
      var ty = hy - dy * tailLen;
      var nx = -dy;
      var ny = dx;

      var colors = pal.meteorColors[mt.colorIdx % pal.meteorColors.length];
      var halfW = mt.width * s;

      ctx.save();
      // 1. Soft atmospheric aura streak.
      var auraGrad = ctx.createLinearGradient(hx, hy, tx, ty);
      auraGrad.addColorStop(0.0, rgbaArr(colors.mid, alpha * (isDark ? 0.42 : 0.32)));
      auraGrad.addColorStop(0.45, rgbaArr(colors.tail, alpha * (isDark ? 0.18 : 0.14)));
      auraGrad.addColorStop(1.0, rgbaArr(colors.tail, 0));
      ctx.strokeStyle = auraGrad;
      ctx.lineWidth = halfW * 4.4;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(hx, hy);
      ctx.lineTo(tx, ty);
      ctx.stroke();

      // 2. Tapered main luminous ribbon.
      var tailGrad = ctx.createLinearGradient(hx, hy, tx, ty);
      tailGrad.addColorStop(0.0, rgbaArr(colors.head, alpha * 0.94));
      tailGrad.addColorStop(0.14, rgbaArr(colors.mid, alpha * 0.85));
      tailGrad.addColorStop(0.55, rgbaArr(colors.tail, alpha * (isDark ? 0.44 : 0.42)));
      tailGrad.addColorStop(1.0, rgbaArr(colors.tail, 0));
      ctx.fillStyle = tailGrad;
      ctx.beginPath();
      ctx.moveTo(hx + nx * halfW, hy + ny * halfW);
      ctx.lineTo(tx, ty);
      ctx.lineTo(hx - nx * halfW, hy - ny * halfW);
      ctx.closePath();
      ctx.fill();

      // 3. Razor-thin white starlight inner filament.
      var coreW = Math.max(0.7 * s, halfW * 0.42);
      var ctxX = hx - dx * tailLen * 0.56;
      var ctxY = hy - dy * tailLen * 0.56;
      var coreGrad = ctx.createLinearGradient(hx, hy, ctxX, ctxY);
      coreGrad.addColorStop(0.0, "rgba(255,255,255," + (alpha * 0.96).toFixed(3) + ")");
      coreGrad.addColorStop(1.0, "rgba(255,255,255,0)");
      ctx.fillStyle = coreGrad;
      ctx.beginPath();
      ctx.moveTo(hx + nx * coreW, hy + ny * coreW);
      ctx.lineTo(ctxX, ctxY);
      ctx.lineTo(hx - nx * coreW, hy - ny * coreW);
      ctx.closePath();
      ctx.fill();

      // 4. Radiant head bloom + tiny 4-point glint.
      var glowR = 13.5 * s;
      var glow = ctx.createRadialGradient(hx, hy, 0, hx, hy, glowR);
      glow.addColorStop(0.0, "rgba(255,255,255," + (alpha * 0.96).toFixed(3) + ")");
      glow.addColorStop(0.28, rgbaArr(colors.mid, alpha * (isDark ? 0.68 : 0.56)));
      glow.addColorStop(0.62, rgbaArr(colors.tail, alpha * (isDark ? 0.24 : 0.2)));
      glow.addColorStop(1.0, rgbaArr(colors.tail, 0));
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(hx, hy, glowR, 0, Math.PI * 2);
      ctx.fill();

      drawStar(
        ctx,
        hx,
        hy,
        6.2 * s * (0.85 + 0.18 * Math.sin(t * 7.5 + mt.phase)),
        colors.starHex,
        alpha * 0.92,
        14
      );
      ctx.restore();
    }
  }

  function updateTypewriterSubtitle(t) {
    if (state.subtitleEffect !== "typewriter" || !dom.subtitleText) return;
    if (state.subtitleLivePreview) {
      dom.subtitleText.textContent = state.subtitleFull;
      if (dom.subtitleCursor) {
        dom.subtitleCursor.style.opacity = "1";
      }
      return;
    }
    var chars = state.subtitleChars;
    var total = chars.length;
    if (total > 0) {
      var p = clamp01((t - 0.42) / (1.45 - 0.42));
      var count = p > 0 ? Math.min(total, Math.ceil(p * total)) : 0;
      if (count !== state.lastTypewriterCount) {
        state.lastTypewriterCount = count;
        dom.subtitleText.textContent = chars.slice(0, count).join("");
      }
    }
    if (dom.subtitleCursor) {
      var blink = 0.32 + 0.68 * (0.5 + 0.5 * Math.cos(Math.PI * 2 * 1.1 * (t - 1.35)));
      dom.subtitleCursor.style.opacity = blink.toFixed(3);
    }
  }

  function renderFrame(nowMs) {
    if (!dom.canvas) return;
    var ctx = dom.canvas.getContext("2d");
    if (!ctx) return;

    var t = state.playing ? Math.max(0, (nowMs - state.animStartMs) / 1000) : 0;
    var subtitleBaseMs = state.subtitleAnimStartMs || state.animStartMs;
    var subtitleT = state.playing ? Math.max(0, (nowMs - subtitleBaseMs) / 1000) : 0;
    var w = state.width;
    var h = state.height;
    var pal = PALETTES[state.theme] || PALETTES.light;
    var fadeIn = state.playing ? easeOutCubic(t / 0.85) : 0;
    var preset = state.animationPreset;

    ctx.save();
    ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    if (state.playing) {
      updateTypewriterSubtitle(subtitleT);

      if (preset !== "minimal") {
        drawOrbitalArcs(ctx, t, pal);

        if (preset === "sakura") {
          var i;
          for (i = 0; i < state.petals.length; i++) {
            if (state.petals[i].layer === 0) {
              drawSinglePetal(ctx, state.petals[i], t, fadeIn, pal.sakuraColors);
            }
          }
          drawStars(ctx, t, fadeIn, pal);
          for (i = 0; i < state.petals.length; i++) {
            if (state.petals[i].layer === 1) {
              drawSinglePetal(ctx, state.petals[i], t, fadeIn, pal.sakuraColors);
            }
          }
          for (i = 0; i < state.petals.length; i++) {
            if (state.petals[i].layer === 2) {
              drawSinglePetal(ctx, state.petals[i], t, fadeIn, pal.sakuraColors);
            }
          }
        } else if (preset === "meteor") {
          drawMotes(ctx, t, fadeIn);
          drawStars(ctx, t, fadeIn, pal);
          drawMeteors(ctx, t, fadeIn, pal);
        } else {
          if (state.theme === "light") {
            for (var pIdx = 0; pIdx < state.petals.length; pIdx++) {
              drawSinglePetal(ctx, state.petals[pIdx], t, fadeIn, pal.petalColors);
            }
          } else {
            drawMotes(ctx, t, fadeIn);
          }
          drawStars(ctx, t, fadeIn, pal);
        }
      }
    }

    ctx.restore();
    state.rafId = window.requestAnimationFrame(renderFrame);
  }

  function ensureCanvasLoop() {
    if (!state.rafId) {
      state.rafId = window.requestAnimationFrame(renderFrame);
    }
  }

  function applyTheme(theme, animationPreset) {
    var normalized = theme === "dark" ? "dark" : "light";
    var preset = normalizeAnimationPreset(animationPreset || state.animationPreset);
    var changed = normalized !== state.theme || preset !== state.animationPreset;
    state.theme = normalized;
    state.animationPreset = preset;
    dom.html.setAttribute("data-theme", normalized);
    if (dom.root) {
      dom.root.setAttribute("data-animation", preset);
    }
    if (dom.btnTheme) {
      dom.btnTheme.textContent = normalized === "dark" ? "切换亮色" : "切换暗色";
    }
    if (
      changed ||
      (preset !== "minimal" && !state.petals.length && !state.motes.length && !state.meteors.length)
    ) {
      initParticles(normalized, preset);
    }
  }

  function applySubtitle(subtitleText, effect) {
    var text = typeof subtitleText === "string" ? subtitleText : "";
    var normalizedEffect = normalizeSubtitleEffect(effect);
    state.subtitleFull = text;
    state.subtitleChars = splitCodePoints(text);
    state.subtitleEffect = normalizedEffect;
    state.subtitleLivePreview = false;
    state.lastTypewriterCount = -1;

    dom.subtitle.classList.toggle("is-hidden", !text);
    dom.subtitle.classList.toggle("subtitle--latin", Boolean(text) && /^[\x00-\x7F]+$/.test(text));
    dom.subtitle.classList.toggle("subtitle--fade_up", normalizedEffect === "fade_up");
    dom.subtitle.classList.toggle("subtitle--typewriter", normalizedEffect === "typewriter");
    dom.subtitle.classList.toggle("subtitle--shimmer", normalizedEffect === "shimmer");

    if (dom.subtitleText) {
      dom.subtitleText.textContent = normalizedEffect === "typewriter" ? "" : text;
    } else {
      dom.subtitle.textContent = normalizedEffect === "typewriter" ? "" : text;
    }
    if (dom.subtitleCursor) {
      dom.subtitleCursor.style.opacity = "1";
    }
  }

  function applyHeroFadeIn(ms) {
    var normalized = normalizeHeroFadeInMs(ms);
    state.heroFadeInMs = normalized;
    if (dom.heroLayer) {
      dom.heroLayer.style.setProperty("--hero-fade-in-ms", normalized + "ms");
      dom.heroLayer.setAttribute("data-hero-fade", normalized <= 0 ? "instant" : "fade");
    }
  }

  function applyHero(heroUrl) {
    var url = typeof heroUrl === "string" ? heroUrl.trim() : "";
    if (!url) {
      state.heroToken += 1;
      state.heroUrl = "";
      dom.heroImg.removeAttribute("src");
      dom.heroLayer.setAttribute("data-hero-mode", "degraded");
      return;
    }

    if (
      url === state.heroUrl &&
      dom.heroImg.complete &&
      dom.heroImg.naturalWidth > 0 &&
      dom.heroLayer.getAttribute("data-hero-mode") !== "pending"
    ) {
      var existingAr = dom.heroImg.naturalWidth / Math.max(1, dom.heroImg.naturalHeight);
      dom.heroLayer.setAttribute("data-hero-mode", existingAr >= WIDESCREEN_AR_THRESHOLD ? "wide" : "portrait");
      return;
    }

    var token = ++state.heroToken;
    state.heroUrl = url;
    dom.heroLayer.setAttribute("data-hero-mode", "pending");

    dom.heroImg.onload = function () {
      if (token !== state.heroToken) return;
      var w = dom.heroImg.naturalWidth;
      var h = dom.heroImg.naturalHeight;
      if (w > 0 && h > 0) {
        var ar = w / h;
        dom.heroLayer.setAttribute("data-hero-mode", ar >= WIDESCREEN_AR_THRESHOLD ? "wide" : "portrait");
      } else {
        dom.heroLayer.setAttribute("data-hero-mode", "degraded");
      }
    };
    dom.heroImg.onerror = function () {
      if (token !== state.heroToken) return;
      dom.heroLayer.setAttribute("data-hero-mode", "degraded");
    };
    dom.heroImg.src = url;
  }

  function applyLogo(logoUrl) {
    var url = typeof logoUrl === "string" ? logoUrl.trim() : "";
    if (!url) {
      state.logoToken += 1;
      state.logoUrl = "";
      dom.logoImg.classList.add("is-hidden");
      dom.logoFallback.classList.remove("is-hidden");
      return;
    }

    if (url === state.logoUrl && dom.logoImg.complete && dom.logoImg.naturalWidth > 0) {
      dom.logoImg.classList.remove("is-hidden");
      dom.logoFallback.classList.add("is-hidden");
      return;
    }

    var token = ++state.logoToken;
    state.logoUrl = url;
    dom.logoImg.onload = function () {
      if (token !== state.logoToken) return;
      if (dom.logoImg.naturalWidth > 0) {
        dom.logoImg.classList.remove("is-hidden");
        dom.logoFallback.classList.add("is-hidden");
      } else {
        dom.logoImg.classList.add("is-hidden");
        dom.logoFallback.classList.remove("is-hidden");
      }
    };
    dom.logoImg.onerror = function () {
      if (token !== state.logoToken) return;
      dom.logoImg.classList.add("is-hidden");
      dom.logoFallback.classList.remove("is-hidden");
    };
    dom.logoImg.src = url;
  }

  function applySticker(stickerUrl, label, caption) {
    var url = typeof stickerUrl === "string" ? stickerUrl.trim() : "";
    var cleanLabel = typeof label === "string" ? label.trim() : "";
    var cleanCaption = typeof caption === "string" ? caption.trim() : "";

    state.stickerLabel = cleanLabel;
    state.stickerCaption = cleanCaption;
    dom.stickerTag.textContent = cleanLabel ? "✦ Gemini · " + cleanLabel : "✦ Gemini";
    dom.stickerCaption.textContent = cleanCaption;

    if (!url) {
      state.stickerToken += 1;
      state.stickerUrl = "";
      dom.stickerImg.removeAttribute("src");
      dom.stickerPill.classList.add("is-hidden");
      return;
    }

    if (url === state.stickerUrl && dom.stickerImg.complete && dom.stickerImg.naturalWidth > 0) {
      dom.stickerPill.classList.toggle("is-hidden", !state.stickerEnabled);
      return;
    }

    var token = ++state.stickerToken;
    state.stickerUrl = url;
    dom.stickerPill.classList.add("is-hidden");

    dom.stickerImg.onload = function () {
      if (token !== state.stickerToken) return;
      if (dom.stickerImg.naturalWidth > 0 && state.stickerEnabled) {
        dom.stickerPill.classList.remove("is-hidden");
      } else {
        dom.stickerPill.classList.add("is-hidden");
      }
    };
    dom.stickerImg.onerror = function () {
      if (token !== state.stickerToken) return;
      dom.stickerPill.classList.add("is-hidden");
    };
    dom.stickerImg.src = url;
  }

  function startOrReplayAnimation() {
    dom.root.classList.remove("is-playing");
    dom.subtitle.classList.remove("is-subtitle-solo");
    state.subtitleLivePreview = false;
    state.lastTypewriterCount = -1;
    if (dom.subtitleText) {
      dom.subtitleText.textContent = state.subtitleEffect === "typewriter" ? "" : state.subtitleFull;
    }
    if (dom.subtitleCursor) {
      dom.subtitleCursor.style.opacity = "1";
    }
    void dom.root.offsetWidth;
    state.animStartMs = performance.now();
    state.subtitleAnimStartMs = state.animStartMs;
    state.playing = true;
    window.__SPLASH_PLAYING__ = true;
    dom.root.classList.add("is-playing");
    ensureCanvasLoop();
  }

  function replaySubtitleEntrance() {
    if (!state.playing) {
      startOrReplayAnimation();
      return;
    }
    state.subtitleLivePreview = false;
    state.lastTypewriterCount = -1;
    dom.subtitle.classList.remove("is-subtitle-solo");
    dom.subtitle.style.animation = "none";
    if (dom.subtitleText) {
      dom.subtitleText.textContent = state.subtitleEffect === "typewriter" ? "" : state.subtitleFull;
      dom.subtitleText.style.animation = "none";
    }
    if (dom.subtitleCursor) {
      dom.subtitleCursor.style.opacity = "1";
    }
    void dom.subtitle.offsetWidth;
    dom.subtitle.style.animation = "";
    if (dom.subtitleText) {
      dom.subtitleText.style.animation = "";
    }
    state.subtitleAnimStartMs = performance.now() - 360;
    dom.subtitle.classList.add("is-subtitle-solo");
    ensureCanvasLoop();
  }

  function isDefaultQuote(text) {
    var trimmed = typeof text === "string" ? text.trim() : "";
    if (!trimmed) return false;
    var groups = [STANDALONE_QUOTES.light, STANDALONE_QUOTES.dark];
    for (var g = 0; g < groups.length; g++) {
      for (var i = 0; i < groups[g].length; i++) {
        if (groups[g][i] === trimmed) return true;
      }
    }
    return false;
  }

  function updateButtonGroup(buttons, attrName, activeValue) {
    if (!buttons || !buttons.length) return;
    for (var i = 0; i < buttons.length; i++) {
      var btn = buttons[i];
      var isActive = btn.getAttribute(attrName) === activeValue;
      btn.classList.toggle("is-active", isActive);
      btn.setAttribute("aria-pressed", isActive ? "true" : "false");
    }
  }

  function syncCustomizerControls(forceInputs) {
    if (!state.standalone) return;
    if (dom.inputBrandTitle && (forceInputs || document.activeElement !== dom.inputBrandTitle)) {
      dom.inputBrandTitle.value = state.brandTitle || "Antigravity";
    }
    if (dom.inputSubtitle && (forceInputs || document.activeElement !== dom.inputSubtitle)) {
      dom.inputSubtitle.value = state.subtitleFull || "";
    }
    updateButtonGroup(dom.presetBtns, "data-animation", state.animationPreset);
    updateButtonGroup(dom.effectBtns, "data-subtitle-effect", state.subtitleEffect);
    updateButtonGroup(dom.themeChoiceBtns, "data-theme-choice", state.theme);
    if (dom.toggleSticker) {
      dom.toggleSticker.checked = Boolean(state.stickerEnabled);
    }
    if (dom.inputHeroFadeIn) {
      dom.inputHeroFadeIn.value = String(state.heroFadeInMs);
    }
    if (dom.heroFadeInValue) {
      dom.heroFadeInValue.textContent = formatSecondsText(state.heroFadeInMs);
    }
  }

  function setDrawerOpen(open) {
    var shouldOpen = Boolean(open) && state.standalone;
    state.drawerOpen = shouldOpen;
    if (dom.drawer) {
      dom.drawer.classList.toggle("is-open", shouldOpen);
      dom.drawer.setAttribute("aria-hidden", shouldOpen ? "false" : "true");
    }
    if (dom.btnCustomize) {
      dom.btnCustomize.classList.toggle("is-active", shouldOpen);
      dom.btnCustomize.setAttribute("aria-expanded", shouldOpen ? "true" : "false");
    }
    if (shouldOpen) {
      syncCustomizerControls(true);
    }
  }

  function showToast(message) {
    if (!state.standalone || !dom.toast) return;
    dom.toast.textContent = message;
    dom.toast.classList.add("is-visible");
    if (state.toastTimer) {
      window.clearTimeout(state.toastTimer);
    }
    state.toastTimer = window.setTimeout(function () {
      state.toastTimer = 0;
      if (dom.toast) {
        dom.toast.classList.remove("is-visible");
      }
    }, 2200);
  }

  function applyEditedBrandAndSubtitle() {
    var rawTitle = dom.inputBrandTitle ? dom.inputBrandTitle.value.trim() : state.brandTitle;
    var nextTitle = rawTitle || "Antigravity";
    state.brandTitle = nextTitle;
    dom.title.textContent = nextTitle;
    if (dom.inputBrandTitle && !rawTitle) {
      dom.inputBrandTitle.value = nextTitle;
    }

    var nextSubtitle = dom.inputSubtitle ? dom.inputSubtitle.value.trim() : state.subtitleFull;
    if (!nextSubtitle) {
      state.subtitleCustomized = false;
    } else if (nextSubtitle !== state.defaultSubtitle) {
      state.subtitleCustomized = !isDefaultQuote(nextSubtitle);
    }
    applySubtitle(nextSubtitle, state.subtitleEffect);
  }

  function switchStandaloneTheme(nextTheme) {
    if (!state.standalone) return;
    var theme = nextTheme === "dark" ? "dark" : "light";
    var rawTitle = dom.inputBrandTitle ? dom.inputBrandTitle.value.trim() : state.brandTitle;
    var activeTitle = rawTitle || "Antigravity";
    var currentSubtitle = dom.inputSubtitle ? dom.inputSubtitle.value.trim() : state.subtitleFull;
    var nextSubtitle = currentSubtitle;

    if (!state.subtitleCustomized) {
      var quotes = STANDALONE_QUOTES[theme] || STANDALONE_QUOTES.light;
      nextSubtitle = pickRandom(quotes);
      state.defaultSubtitle = nextSubtitle;
    }

    state.brandTitle = activeTitle;
    dom.title.textContent = activeTitle;
    applyTheme(theme, state.animationPreset);
    applySubtitle(nextSubtitle, state.subtitleEffect);
    applyHero("../assets/heroes/hero_" + theme + ".png");
    syncCustomizerControls(true);
    startOrReplayAnimation();

    if (state.subtitleCustomized) {
      showToast("已切换为" + (theme === "dark" ? "暗色" : "亮色") + "主题，已保留自定义副标题");
    }
  }

  function buildExportConfig() {
    var titleInput = dom.inputBrandTitle ? dom.inputBrandTitle.value.trim() : "";
    var activeTitle = titleInput || state.brandTitle || "Antigravity";
    var subtitleInput = dom.inputSubtitle ? dom.inputSubtitle.value.trim() : state.subtitleFull.trim();
    var lightQuotes = STANDALONE_QUOTES.light.slice();
    var darkQuotes = STANDALONE_QUOTES.dark.slice();
    var targetQuotes = state.theme === "dark" ? darkQuotes : lightQuotes;

    if (subtitleInput) {
      if (state.subtitleCustomized) {
        if (state.theme === "dark") {
          darkQuotes = [subtitleInput];
        } else {
          lightQuotes = [subtitleInput];
        }
      } else {
        var reordered = [subtitleInput];
        for (var i = 0; i < targetQuotes.length; i++) {
          if (targetQuotes[i] !== subtitleInput) {
            reordered.push(targetQuotes[i]);
          }
        }
        if (state.theme === "dark") {
          darkQuotes = reordered;
        } else {
          lightQuotes = reordered;
        }
      }
    }

    return {
      renderer: "web",
      theme: state.theme,
      animation_preset: state.animationPreset,
      subtitle_effect: state.subtitleEffect,
      min_duration_ms: 2800,
      max_duration_ms: 4200,
      fade_in_ms: 350,
      fade_out_ms: 450,
      hero_fade_in_ms: state.heroFadeInMs,
      sound_enabled: true,
      sound_volume: 0.45,
      sticker_enabled: Boolean(state.stickerEnabled),
      antigravity_exe: "",
      antigravity_args: [],
      inherit_shortcut_args: true,
      brand_title: activeTitle,
      quotes: {
        light: lightQuotes,
        dark: darkQuotes,
      },
      sticker_captions: STANDALONE_CAPTIONS.slice(),
    };
  }

  function buildExportConfigJson() {
    return JSON.stringify(buildExportConfig(), null, 2) + "\n";
  }

  function exportConfigFile() {
    if (!state.standalone) return;
    var jsonText = buildExportConfigJson();
    var blob = new Blob([jsonText], { type: "application/json;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "config.json";
    anchor.style.display = "none";
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    window.setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1000);
    showToast("已导出 config.json");
  }

  function triggerSkip() {
    if (state.standalone || state.skipped) return;
    state.skipped = true;
    document.title = SKIP_SENTINEL;
  }

  function buildStandaloneConfig(themeOverride) {
    var params = new URLSearchParams(window.location.search);
    var urlTheme = params.get("theme");
    var urlAnimation = params.get("animation");
    var urlSubtitleEffect = params.get("subtitleEffect");
    var urlHeroFadeIn = params.get("heroFadeIn");
    var isPreview = params.get("preview") === "1";
    var prefersDark =
      window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    var theme =
      themeOverride === "light" || themeOverride === "dark"
        ? themeOverride
        : urlTheme === "light" || urlTheme === "dark"
        ? urlTheme
        : prefersDark
        ? "dark"
        : "light";

    var sticker = pickRandom(STANDALONE_STICKERS);
    var quotes = STANDALONE_QUOTES[theme] || STANDALONE_QUOTES.light;
    var subtitle = pickRandom(quotes);
    var caption = pickRandom(STANDALONE_CAPTIONS);

    return {
      theme: theme,
      animationPreset: normalizeAnimationPreset(urlAnimation),
      subtitleEffect: normalizeSubtitleEffect(urlSubtitleEffect),
      heroFadeInMs: normalizeHeroFadeInMs(urlHeroFadeIn),
      brandTitle: "Antigravity",
      subtitle: subtitle,
      logoUrl: "../assets/logo/antigravity-gemini.svg",
      heroUrl: "../assets/heroes/hero_" + theme + ".png",
      stickerUrl: "../assets/stickers/" + sticker.file,
      stickerLabel: sticker.label,
      stickerCaption: caption,
      stickerEnabled: true,
      standalone: true,
      preview: isPreview,
    };
  }

  function bindEvents() {
    var i;

    window.addEventListener("resize", function () {
      resizeCanvas();
      if (state.theme === "dark" || state.animationPreset === "meteor") {
        initParticles(state.theme, state.animationPreset);
      }
    });

    window.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        if (state.standalone && state.drawerOpen) {
          ev.preventDefault();
          setDrawerOpen(false);
          return;
        }
        triggerSkip();
      }
    });

    dom.root.addEventListener("click", function () {
      if (!state.standalone) {
        triggerSkip();
      }
    });

    if (dom.toolbar) {
      dom.toolbar.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
      });
    }

    if (dom.drawer) {
      dom.drawer.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
      });
    }

    if (dom.btnTheme) {
      dom.btnTheme.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
        var nextTheme = state.theme === "dark" ? "light" : "dark";
        switchStandaloneTheme(nextTheme);
      });
    }

    if (dom.btnReplay) {
      dom.btnReplay.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
        startOrReplayAnimation();
      });
    }

    if (dom.btnCustomize) {
      dom.btnCustomize.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
        setDrawerOpen(!state.drawerOpen);
      });
    }

    if (dom.btnCloseDrawer) {
      dom.btnCloseDrawer.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
        setDrawerOpen(false);
      });
    }

    if (dom.inputBrandTitle) {
      dom.inputBrandTitle.addEventListener("input", function () {
        if (!state.standalone) return;
        var nextTitle = dom.inputBrandTitle.value.trim() || "Antigravity";
        state.brandTitle = nextTitle;
        dom.title.textContent = nextTitle;
      });
      dom.inputBrandTitle.addEventListener("keydown", function (ev) {
        if (!state.standalone) return;
        if (ev.key === "Enter") {
          ev.preventDefault();
          applyEditedBrandAndSubtitle();
          startOrReplayAnimation();
        }
      });
    }

    if (dom.inputSubtitle) {
      dom.inputSubtitle.addEventListener("input", function () {
        if (!state.standalone) return;
        var val = dom.inputSubtitle.value;
        var trimmed = val.trim();
        state.subtitleFull = trimmed;
        state.subtitleChars = splitCodePoints(trimmed);
        state.subtitleCustomized = Boolean(trimmed) && !isDefaultQuote(trimmed);
        state.subtitleLivePreview = true;
        state.lastTypewriterCount = state.subtitleChars.length;
        dom.subtitle.classList.toggle("is-hidden", !trimmed);
        dom.subtitle.classList.toggle("subtitle--latin", Boolean(trimmed) && /^[\x00-\x7F]+$/.test(trimmed));
        if (dom.subtitleText) {
          dom.subtitleText.textContent = trimmed;
        } else {
          dom.subtitle.textContent = trimmed;
        }
      });
      dom.inputSubtitle.addEventListener("keydown", function (ev) {
        if (!state.standalone) return;
        if (ev.key === "Enter") {
          ev.preventDefault();
          applyEditedBrandAndSubtitle();
          startOrReplayAnimation();
        }
      });
    }

    if (dom.presetBtns && dom.presetBtns.length) {
      for (i = 0; i < dom.presetBtns.length; i++) {
        (function (btn) {
          btn.addEventListener("click", function (ev) {
            if (!state.standalone) return;
            ev.stopPropagation();
            var preset = normalizeAnimationPreset(btn.getAttribute("data-animation"));
            applyEditedBrandAndSubtitle();
            applyTheme(state.theme, preset);
            syncCustomizerControls(false);
            startOrReplayAnimation();
          });
        })(dom.presetBtns[i]);
      }
    }

    if (dom.effectBtns && dom.effectBtns.length) {
      for (i = 0; i < dom.effectBtns.length; i++) {
        (function (btn) {
          btn.addEventListener("click", function (ev) {
            if (!state.standalone) return;
            ev.stopPropagation();
            var effect = normalizeSubtitleEffect(btn.getAttribute("data-subtitle-effect"));
            var subtitleVal = dom.inputSubtitle ? dom.inputSubtitle.value.trim() : state.subtitleFull;
            if (!subtitleVal) {
              state.subtitleCustomized = false;
            } else if (subtitleVal !== state.defaultSubtitle) {
              state.subtitleCustomized = !isDefaultQuote(subtitleVal);
            }
            applySubtitle(subtitleVal, effect);
            syncCustomizerControls(false);
            replaySubtitleEntrance();
          });
        })(dom.effectBtns[i]);
      }
    }

    if (dom.themeChoiceBtns && dom.themeChoiceBtns.length) {
      for (i = 0; i < dom.themeChoiceBtns.length; i++) {
        (function (btn) {
          btn.addEventListener("click", function (ev) {
            if (!state.standalone) return;
            ev.stopPropagation();
            var choice = btn.getAttribute("data-theme-choice") === "dark" ? "dark" : "light";
            switchStandaloneTheme(choice);
          });
        })(dom.themeChoiceBtns[i]);
      }
    }

    if (dom.toggleSticker) {
      dom.toggleSticker.addEventListener("change", function () {
        if (!state.standalone) return;
        state.stickerEnabled = Boolean(dom.toggleSticker.checked);
        if (state.stickerEnabled && state.stickerUrl && dom.stickerImg.naturalWidth > 0) {
          dom.stickerPill.classList.remove("is-hidden");
        } else {
          dom.stickerPill.classList.add("is-hidden");
        }
      });
    }

    if (dom.inputHeroFadeIn) {
      dom.inputHeroFadeIn.addEventListener("input", function () {
        if (!state.standalone) return;
        var ms = normalizeHeroFadeInMs(dom.inputHeroFadeIn.value);
        applyHeroFadeIn(ms);
        if (dom.heroFadeInValue) {
          dom.heroFadeInValue.textContent = formatSecondsText(ms);
        }
      });
      dom.inputHeroFadeIn.addEventListener("change", function () {
        if (!state.standalone) return;
        var ms = normalizeHeroFadeInMs(dom.inputHeroFadeIn.value);
        applyHeroFadeIn(ms);
        if (dom.heroFadeInValue) {
          dom.heroFadeInValue.textContent = formatSecondsText(ms);
        }
        startOrReplayAnimation();
      });
    }

    if (dom.btnApplyReplay) {
      dom.btnApplyReplay.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
        applyEditedBrandAndSubtitle();
        syncCustomizerControls(false);
        startOrReplayAnimation();
      });
    }

    if (dom.btnExportConfig) {
      dom.btnExportConfig.addEventListener("click", function (ev) {
        if (!state.standalone) return;
        ev.stopPropagation();
        exportConfigFile();
      });
    }
  }

  window.initSplash = function (config) {
    if (!dom.root) {
      cacheDom();
    }
    var cfg = config || {};
    state.initialized = true;
    state.skipped = false;
    state.standalone = Boolean(cfg.standalone);
    state.preview = Boolean(cfg.preview);
    state.stickerEnabled = typeof cfg.stickerEnabled === "boolean" ? cfg.stickerEnabled : true;
    dom.body.classList.toggle("is-standalone", state.standalone);
    dom.body.classList.toggle("is-preview", state.preview);

    if (!state.standalone) {
      setDrawerOpen(false);
    }

    resizeCanvas();
    applyTheme(cfg.theme === "dark" ? "dark" : "light", cfg.animationPreset);

    var title = typeof cfg.brandTitle === "string" && cfg.brandTitle.trim() ? cfg.brandTitle.trim() : "Antigravity";
    state.brandTitle = title;
    dom.title.textContent = title;
    if (!state.standalone && document.title !== SKIP_SENTINEL) {
      document.title = title;
    }
    if (state.standalone) {
      state.defaultSubtitle = typeof cfg.subtitle === "string" ? cfg.subtitle : "";
      state.subtitleCustomized = false;
    }
    applySubtitle(cfg.subtitle, cfg.subtitleEffect);

    applyLogo(cfg.logoUrl);
    applyHeroFadeIn(cfg.heroFadeInMs);
    applyHero(cfg.heroUrl);
    applySticker(cfg.stickerUrl, cfg.stickerLabel, cfg.stickerCaption);

    if (state.standalone) {
      syncCustomizerControls(true);
    }

    if (cfg.deferPlay) {
      state.playing = false;
      window.__SPLASH_PLAYING__ = false;
      dom.root.classList.remove("is-playing");
      ensureCanvasLoop();
      return;
    }

    startOrReplayAnimation();
  };

  window.replaySplash = startOrReplayAnimation;
  window.buildExportConfigJson = buildExportConfigJson;
  window.__SPLASH_STATE__ = state;

  document.addEventListener("DOMContentLoaded", function () {
    cacheDom();
    bindEvents();
    resizeCanvas();

    if (window.__SPLASH_CONFIG__) {
      if (!state.initialized || (!state.playing && !window.__SPLASH_CONFIG__.deferPlay)) {
        window.initSplash(window.__SPLASH_CONFIG__);
      }
      return;
    }
    if (window.__SPLASH_EMBEDDED__) {
      return;
    }
    if (!state.initialized) {
      var params = new URLSearchParams(window.location.search);
      window.initSplash(buildStandaloneConfig());
      if (state.standalone && params.get("customize") === "1") {
        setDrawerOpen(true);
      }
    }
  });
})();
