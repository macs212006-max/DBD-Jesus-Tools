"""
DBD Jesus Tools v. 1.1
"""

WIDGET_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>DBD Match Scoreboard</title>
<style>
  * { box-sizing: border-box; }
  html {
    /* Форсируем чёткий рендеринг — OBS Chromium иногда применяет
       субпиксельное масштабирование которое даёт размытие */
    image-rendering: -webkit-optimize-contrast;
    image-rendering: crisp-edges;
    -webkit-font-smoothing: subpixel-antialiased;
    text-rendering: geometricPrecision;
  }
  html, body {
    margin: 0; padding: 0;
    background: transparent;
    font-family: 'Segoe UI', 'Arial', sans-serif;
    overflow: hidden;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }

  .card {
    display: inline-flex;
    flex-direction: row;
    border-radius: 14px;
    overflow: hidden;
    color: #fff;
    box-shadow: 0 4px 24px rgba(0,0,0,0.35);
    --card-shadow: 0 4px 24px rgba(0,0,0,0.35);
    position: relative;
    min-width: 380px;
    padding-left: 5px;
  }
  .card.portrait-right { flex-direction: row-reverse; padding-left: 0; padding-right: 5px; }

  /* Два независимых слоя фона — изображение и цвет */
  .bg-image, .bg-color {
    position: absolute;
    top: 0; right: 0; bottom: 0; left: 0;
    z-index: 0;
    pointer-events: none;
  }
  .bg-image {
    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
  }
  /* Изображение не покрывает портрет */
  .card:not(.portrait-right) .bg-image.no-portrait-bg {
    left: 145px;
    right: 0;
    top: 0;
    bottom: 0;
  }
  .card.portrait-right .bg-image.no-portrait-bg {
    left: 0;
    right: 145px;
    top: 0;
    bottom: 0;
  }
  /* Когда изображение не должно покрывать портрет */
  /* right-bg-color — служебный элемент, скрыт (фон теперь через right-col background-color) */
  .right-bg-color { display: none; }

  .portrait-col {
    width: 140px;
    flex-shrink: 0;
    position: relative;
    z-index: 1;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    overflow: hidden;
  }

  /* Плашка убийцы/игрока */
  .portrait-overlay {
    position: relative;
    z-index: 1;
    padding: 6px 8px;
    line-height: 1.35;
    width: 100%;
    box-sizing: border-box;
  }
  /* killer_bottom: текст внутри плашки прижат к низу */
  .portrait-overlay.killer-bottom {
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    min-height: 44px;
  }
  .portrait-killer {
    font-weight: 700;
    font-size: 13px;
    display: block;
  }
  .portrait-player {
    opacity: .8;
    font-size: 11px;
    margin-top: 2px;
    display: block;
  }
  .portrait-team {
    opacity: .7;
    font-size: 10px;
    margin-top: 1px;
    display: block;
  }
  .portrait-img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: contain;
    transform-origin: center center;
    transition: transform 0.2s ease;
  }
  .portrait-placeholder {
    position: absolute; top: 0; right: 0; bottom: 0; left: 0;
    display: flex; align-items: center; justify-content: center;
    opacity: 0.22; color: #fff;
  }
  /* Плашка убийцы/игрока — всегда внизу portrait-col (justify-content:flex-end) */
  /* killer_bottom=true: текст прижат к низу плашки */


  .right-col {
    display: flex;
    flex-direction: column;
    padding: 12px 16px;
    min-width: 260px;
    flex: 1;
    position: relative;
    z-index: 1;
  }

  .header {
    font-size: 13px;
    font-weight: 600;
    opacity: .85;
    letter-spacing: .3px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .format-label {
    font-size: 12px;
    opacity: .6;
    margin-top: 5px;
  }

  .teams-grid {
    display: grid;
    grid-template-columns: max-content max-content;
    column-gap: 2px;
    align-items: center;
    margin-top: 9px;
    row-gap: 2px;
  }
  .team-name {
    font-size: 15px;
    font-weight: 600;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
    display: flex;
    align-items: center;
  }
  .team-score {
    font-size: 18px;
    font-weight: 800;
    /* Tabular numbers: все цифры одинаковой ширины — нет сдвигов */
    font-variant-numeric: tabular-nums;
    font-feature-settings: "tnum";
    text-align: right;
    width: 48px;
  }
  .team-dot {
    display: inline-block;
    width: 8px; height: 8px; border-radius: 50%;
    margin-right: 6px;
    flex-shrink: 0;
  }

  .wincon-plate {
    margin-top: 9px;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 5px 9px;
    border: 1px solid rgba(255,255,255,0.18);
    border-radius: 8px;
    background: rgba(255,255,255,0.04);
    width: fit-content;
    white-space: nowrap;
  }
  .wincon-diamond {
    width: 9px; height: 9px;
    transform: rotate(45deg);
    flex-shrink: 0;
  }
  .wincon-label {
    font-size: 10px;
    letter-spacing: 1.5px;
    opacity: .78;
    margin-right: 4px;
  }
  .wincon-value {
    font-size: 13px;
    font-weight: 700;
  }

  .rotation-plate {
    margin-top: 9px;
    padding-top: 8px;
    border-top: 1px solid rgba(255,255,255,0.12);
  }
  /* Зона для обычных слайдов (ростер, пик, убийцы) — фиксированная высота с абсолютным позиционированием */
  .rotation-slots {
    position: relative;
    min-height: 46px;
    overflow: hidden;
  }
  .rotation-slide {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    justify-content: center;
    opacity: 0;
    transition: opacity .5s ease;
    max-width: 100%;
    overflow: hidden;
  }
  .rotation-slide.active { opacity: 1; }
  /* Комментарии: слайд с переносом строк.
     Высота .rotation-slots подстраивается через JS под реальный размер. */
  .rotation-slide.comment-slide {
    overflow: visible;
    white-space: normal;
    word-break: break-word;
    overflow-wrap: break-word;
  }
  .comment-text {
    font-size: 11px;
    opacity: .78;
    line-height: 1.35;
    white-space: normal;
    word-break: break-word;
    overflow-wrap: break-word;
    max-width: 100%;
  }
  .rotation-title {
    font-size: 13px;
    font-weight: 700;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .rotation-pick-badge {
    font-size: 10px;
    font-weight: 600;
    opacity: .55;
    text-transform: uppercase;
    letter-spacing: .6px;
    margin-left: 6px;
  }
  .rotation-sub {
    font-size: 11px;
    opacity: .78;
    margin-top: 2px;
    line-height: 1.3;
  }
  .rotation-sub.wrap {
    white-space: normal;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .rotation-sub b { font-weight: 700; opacity: 1; }
</style>
</head>
<body>
  <div class="card" id="card">
    <!-- Слой изображения фона (весь card) -->
    <div class="bg-image" id="bgImage"></div>
    <!-- Слой цвета фона только когда icon_inherit_card_bg=true -->
    <div class="bg-color" id="bgColor" style="display:none"></div>

    <div class="portrait-col" id="portraitCol">
      <img class="portrait-img" id="portraitImg" alt="" style="display:none">
      <div class="portrait-placeholder" id="portraitPlaceholder">
        <svg width="60" height="60" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 2a5 5 0 0 1 5 5v2a5 5 0 0 1-10 0V7a5 5 0 0 1 5-5zm-7 18a7 7 0 0 1 14 0v1H5v-1z"/>
        </svg>
      </div>
      <div class="portrait-overlay" id="portraitOverlay">
        <div class="portrait-killer" id="portraitKiller">&nbsp;</div>
        <div class="portrait-player" id="portraitPlayer">&nbsp;</div>
        <div class="portrait-team" id="portraitTeam"></div>
      </div>
    </div>

    <div class="right-col" id="rightCol">
      <!-- Фон только для right-col когда icon_inherit_card_bg=false -->
      <div class="right-bg-color" id="rightBgColor"></div>
      <div class="header" id="header">&nbsp;</div>
      <div class="format-label" id="formatLabel">&nbsp;</div>
      <div class="teams-grid" id="teamsGrid"></div>
      <div class="wincon-plate" id="winconPlate" style="display:none">
        <div class="wincon-diamond" id="winconDiamond"></div>
        <span class="wincon-label" id="winconLabel"></span>
        <span class="wincon-value" id="winconValue"></span>
      </div>
      <div class="rotation-plate" id="rotationPlate">
        <div class="rotation-slots" id="rotationSlots"></div>
      </div>
    </div>
  </div>

<script>
  const WS_URL = 'ws://localhost:8766';
  const HTTP_BASE = 'http://localhost:8767';

  let rotationTimer = null;
  let rotationIndex = 0;

  const LABEL_WORDS = {
    ru: { title: ['Бо', 'Сет'], lower: ['бо', 'сет'], upper: ['БО', 'СЕТ'] },
    en: { title: ['Bo', 'Set'], lower: ['bo', 'set'], upper: ['BO', 'SET'] },
  };

  function connect() {
    let ws;
    try { ws = new WebSocket(WS_URL); } catch (e) { setTimeout(connect, 2000); return; }
    ws.onmessage = (ev) => { try { render(JSON.parse(ev.data)); } catch (e) { console.error(e); } };
    ws.onclose = () => setTimeout(connect, 2000);
    ws.onerror = () => { try { ws.close(); } catch (e) {} };
  }

  // Масштабирование для чёткого рендеринга в OBS.
  // render_scale > 1 означает что виджет рендерится в большем разрешении
  // и OBS сжимает его — результат чётче чем растяжение маленького виджета.
  let _lastRenderScale = 1;
  function applyGradient(state) {
    const grad = state.background_gradient || {};
    const inheritBg = !!state.icon_inherit_card_bg;
    const bgColorEl = document.getElementById('bgColor');
    const rightBgColor = document.getElementById('rightBgColor');
    const rightCol = document.getElementById('rightCol');
    const target = inheritBg ? bgColorEl : rightCol;
    if (!target) return;

    if (!grad.enabled) {
      target.style.backgroundImage = 'none';
      return;
    }

    const bgColor = (state.background || {}).color || '#000000';
    const bgOpacity = (state.background || {}).opacity || 0.5;
    const dir = grad.direction || 'to bottom';
    const baseColor = hexToRgba(bgColor, bgOpacity);
    let gradientCss;
    if (grad.type === 'transparent') {
      gradientCss = `linear-gradient(${dir}, ${baseColor}, transparent)`;
    } else {
      const c2 = hexToRgba(grad.color2 || '#000000', bgOpacity);
      gradientCss = `linear-gradient(${dir}, ${baseColor}, ${c2})`;
    }
    // Градиент поверх базового цвета — не сбрасывает backgroundColor
    target.style.backgroundImage = gradientCss;
  }

  function applyWidgetWidth(state) {
    const w = state.widget_width || 600;
    const card = document.getElementById('card');
    if (!card) return;
    card.style.width = w + 'px';
  }

  let _customFontLoaded = '';
  function applyCustomFont(state) {
    const cf = state.custom_font || {};
    if (!cf.enabled || !cf.filename || !cf.family) {
      if (_customFontLoaded) {
        document.documentElement.style.fontFamily = '';
        _customFontLoaded = '';
      }
      return;
    }
    if (_customFontLoaded === cf.filename) return;
    _customFontLoaded = cf.filename;
    const fontUrl = `http://localhost:8767/fonts/${encodeURIComponent(cf.filename)}`;
    const style = document.createElement('style');
    style.textContent = `@font-face { font-family: '${cf.family}'; src: url('${fontUrl}'); }`;
    document.head.appendChild(style);
    document.documentElement.style.fontFamily = `'${cf.family}', 'Segoe UI', Arial, sans-serif`;
  }

  function applyRotationPlateWidth(state) {
    const w = state.rotation_plate_width || 100;
    const plate = document.getElementById('rotationPlate');
    if (!plate) return;
    plate.style.maxWidth = w + '%';
  }

  function applyRenderScale(scale) {
    if (!scale || scale <= 1) {
      if (_lastRenderScale !== 1) {
        document.body.style.transform = '';
        document.body.style.transformOrigin = '';
        document.body.style.width = '';
        document.body.style.height = '';
        _lastRenderScale = 1;
      }
      return;
    }
    if (scale === _lastRenderScale) return;
    _lastRenderScale = scale;
    // Уменьшаем body через transform, OBS видит увеличенный контент
    const inv = (1 / scale);
    document.body.style.transformOrigin = 'top left';
    document.body.style.transform = `scale(${inv.toFixed(4)})`;
    document.body.style.width = (100 * scale).toFixed(2) + '%';
    document.body.style.height = (100 * scale).toFixed(2) + '%';
  }

  function applyPortraitOverlay(state, killerText, playerText, teamText) {
    const overlayEl = document.getElementById('portraitOverlay');
    const killerEl  = document.getElementById('portraitKiller');
    const playerEl  = document.getElementById('portraitPlayer');
    const teamEl    = document.getElementById('portraitTeam');
    const ov = state.portrait_overlay || {};
    const ovScale = ov.text_scale || 1;
    const align = ov.text_align || 'left';
    const killerBottom = ov.killer_bottom !== false;

    // Фон плашки
    overlayEl.style.backgroundColor = hexToRgba(ov.color || '#000000', ov.opacity !== undefined ? ov.opacity : 0.55);

    // Размеры шрифта
    killerEl.style.fontSize = Math.round(13 * ovScale) + 'px';
    playerEl.style.fontSize = Math.round(11 * ovScale) + 'px';
    if (teamEl) teamEl.style.fontSize = Math.round(10 * ovScale) + 'px';

    // Текст
    killerEl.textContent = killerText || '';
    playerEl.textContent = playerText || '';
    playerEl.style.display = playerText ? '' : 'none';
    if (teamEl) {
      teamEl.textContent = teamText || '';
      teamEl.style.display = teamText ? '' : 'none';
    }

    // Выравнивание — через padding trick для надёжности
    const padLeft  = align === 'left'   ? '8px' : align === 'center' ? 'auto' : 'auto';
    const padRight = align === 'right'  ? '8px' : align === 'center' ? 'auto' : 'auto';
    [killerEl, playerEl, teamEl].forEach(el => {
      if (!el) return;
      el.style.textAlign = align;
    });

    // killer_bottom: сдвиг текста к низу плашки когда нет ника
    if (killerBottom && !playerText && !teamText) {
      overlayEl.classList.add('killer-bottom');
    } else {
      overlayEl.classList.remove('killer-bottom');
    }
  }

  function applyPortraitScale(state) {
    const img = document.getElementById('portraitImg');
    const scale = state.portrait_scale || 1.0;
    img.style.transform = scale > 1.0 ? `scale(${scale})` : '';
  }

  function applyWrLabelFont(lf, labelEl, valueEl) {
    if (!lf) return;
    const monoFont = '"Courier New", Consolas, monospace';
    const sansFont = '"Segoe UI", Arial, sans-serif';
    // Лейбл
    if (labelEl) {
      labelEl.style.fontSize = (lf.label_size || 10) + 'px';
      labelEl.style.fontWeight = lf.label_bold ? '700' : '';
      labelEl.style.fontFamily = lf.label_mono ? monoFont : sansFont;
    }
    // Значение
    if (valueEl) {
      valueEl.style.fontSize = (lf.value_size || 13) + 'px';
      valueEl.style.fontWeight = lf.value_bold !== false ? '700' : '';
      valueEl.style.fontFamily = lf.value_mono ? monoFont : sansFont;
    }
  }

  function hexToRgba(hex, opacity) {
    hex = (hex || '#000000').replace('#', '');
    if (hex.length === 3) hex = hex.split('').map(c => c + c).join('');
    const r = parseInt(hex.substr(0, 2), 16) || 0;
    const g = parseInt(hex.substr(2, 2), 16) || 0;
    const b = parseInt(hex.substr(4, 2), 16) || 0;
    const a = (opacity === undefined || opacity === null) ? 1 : opacity;
    return `rgba(${r},${g},${b},${a})`;
  }

  function iconUrl(state, filename) {
    if (!filename) return '';
    const enc = encodeURIComponent(filename);
    return state.icons_dir
      ? `${HTTP_BASE}/custom_icons/${enc}`
      : `${HTTP_BASE}/icons/${enc}`;
  }

  function bgImageUrl(filename) {
    return filename ? `${HTTP_BASE}/backgrounds/${encodeURIComponent(filename)}` : '';
  }

  // Капитан — первым и жирным; сабы — в конце в скобках.
  function renderRoster(el, roster) {
    el.innerHTML = '';
    if (!roster || !roster.length) return false;
    const named = roster.filter(p => p && p.name);
    if (!named.length) return false;
    const captain = named.find(p => p.captain) || null;
    const rest = named.filter(p => p !== captain);
    const main = rest.filter(p => !p.sub);
    const subs = rest.filter(p => p.sub);
    let first = true;
    const appendName = (name, bold) => {
      if (!first) el.appendChild(document.createTextNode(', '));
      if (bold) {
        const b = document.createElement('b');
        b.textContent = name;
        el.appendChild(b);
      } else {
        el.appendChild(document.createTextNode(name));
      }
      first = false;
    };
    if (captain) appendName(captain.name, true);
    main.forEach(p => appendName(p.name, false));
    if (subs.length) {
      const subNames = subs.map(p => p.name).join(', ');
      el.appendChild(document.createTextNode((first ? '' : ', ') + '(' + subNames + ')'));
    }
    return true;
  }

  function rosterSignature(roster) {
    if (!roster) return '';
    return roster.map(p => `${p.name}|${p.sub?1:0}|${p.captain?1:0}`).join(';');
  }

  function formatLabel(state) {
    const d = state.derived || {};
    const lang = state.language === 'ru' ? 'ru' : 'en';
    const caseStyle = state.label_case || 'title';
    const words = (LABEL_WORDS[lang] || LABEL_WORDS.ru)[caseStyle] || LABEL_WORDS[lang].title;
    let label = `${words[0]}${state.bo_format} · ${words[1]} ${d.current_set}/${state.bo_format}`;
    if (state.active_set_replay) {
      label += ' · ' + (state.replay_label || '[Replay]');
    }
    return label;
  }

  function fitText(el, minSize) {
    if (!el) return;
    el.style.fontSize = '';
    const cs = window.getComputedStyle(el);
    let size = Math.round(parseFloat(cs.fontSize)) || 11;
    let guard = 0;
    while (el.scrollHeight > el.clientHeight + 1 && size > minSize && guard < 20) {
      size -= 1;
      el.style.fontSize = size + 'px';
      guard++;
    }
  }

  function scaleOf(state, key) {
    return ((state.text_scale || {})[key] || 1.0);
  }

  // Анимация карточки
  let _prevMode = null;

  function _triggerCardAnimation(newMode) {
    const card = document.getElementById('card');
    if (!card) return;

    if (_prevMode === null) {
      // Первое появление — fade + slide up
      card.style.transition = 'none';
      card.style.opacity = '0';
      card.style.transform = 'translateY(10px)';
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          card.style.transition = 'opacity 0.45s ease, transform 0.45s ease';
          card.style.opacity = '1';
          card.style.transform = 'translateY(0)';
        });
      });
    } else if (newMode !== _prevMode) {
      // Смена режима — быстрый flash
      card.style.transition = 'opacity 0.15s ease';
      card.style.opacity = '0.3';
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          card.style.transition = 'opacity 0.3s ease';
          card.style.opacity = '1';
        });
      });
    }
    _prevMode = newMode;
  }

  function render(state) {
    applyCustomFont(state);
    applyRotationPlateWidth(state);
    applyWidgetWidth(state);

    const mode = state.overlay_mode || 'tournament';

    // Сначала рендерим — потом анимируем (не блокируем данные)
    if (mode === 'winstreak') {
      renderWinstreak(state);
    } else if (mode === 'scrims') {
      renderScrims(state);
    } else {
      renderTournament(state);
    }

    _triggerCardAnimation(mode);
  }

  function renderTournament(state) {
    // Останавливаем WR/PB таймер если был активен
    if (wrTimer) { clearInterval(wrTimer); wrTimer = null; }
    // Восстанавливаем элементы, которые могли быть скрыты в режиме Винстрика или Скримов
    document.getElementById('portraitOverlay').style.display = '';
    document.getElementById('portraitPlayer').style.display = '';
    document.getElementById('header').style.display = '';
    document.getElementById('formatLabel').style.display = '';
    document.getElementById('teamsGrid').style.display = '';
    document.getElementById('teamsGrid').style.gridTemplateColumns = 'max-content max-content';
    document.getElementById('teamsGrid').style.flex = '';
    document.getElementById('teamsGrid').style.flexDirection = '';
    document.getElementById('teamsGrid').style.justifyContent = '';
    document.getElementById('rotationPlate').style.display = '';
    document.getElementById('winconDiamond').style.display = '';
    try { document.getElementById('rightCol').style.justifyContent = ''; } catch(e) {}
    document.getElementById('rotationPlate').style.display = '';
    document.getElementById('winconDiamond').style.display = '';
    const fmtEl = document.getElementById('formatLabel');
    fmtEl.style.fontWeight = '';
    fmtEl.style.opacity = '';
    fmtEl.style.fontSize = '';
    const card = document.getElementById('card');
    const d = state.derived || {};
    const bg = state.background || { color: '#000000', opacity: 0.5, image: '', image_opacity: 1 };
    const inheritBg = !!state.icon_inherit_card_bg;
    const colorRgba = hexToRgba(bg.color, bg.opacity);

    // --- Фоновое изображение (весь card) ---
    const bgImageEl = document.getElementById('bgImage');
    if (bg.image) {
      bgImageEl.style.backgroundImage = `url('${bgImageUrl(bg.image)}')`;
      bgImageEl.style.opacity = (bg.image_opacity === undefined ? 1 : bg.image_opacity);
      // Ограничиваем изображение — не покрывает портрет если чекбокс выключен
      const portraitWidth = '145px';
      const isRight = card.classList.contains('portrait-right');
      if (state.bg_image_cover_portrait) {
        bgImageEl.style.left   = '0';
        bgImageEl.style.right  = '0';
        bgImageEl.style.top    = '0';
        bgImageEl.style.bottom = '0';
      } else {
        if (isRight) {
          bgImageEl.style.left   = '0';
          bgImageEl.style.right  = portraitWidth;
        } else {
          bgImageEl.style.left   = portraitWidth;
          bgImageEl.style.right  = '0';
        }
        bgImageEl.style.top    = '0';
        bgImageEl.style.bottom = '0';
      }
    } else {
      bgImageEl.style.backgroundImage = 'none';
      bgImageEl.style.opacity = 0;
      bgImageEl.style.left = '0'; bgImageEl.style.right = '0';
      bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
    }

    // --- Цвет фона: либо весь card (inheritBg=true),
    //     либо только right-col + portrait-col — изолированно ---
    const bgColorEl = document.getElementById('bgColor');
    const rightColEl = document.getElementById('rightCol');

    if (inheritBg) {
      bgColorEl.style.display = '';
      bgColorEl.style.backgroundColor = colorRgba;
      rightColEl.style.backgroundColor = 'transparent';
    } else {
      bgColorEl.style.display = 'none';
      rightColEl.style.backgroundColor = colorRgba;
    }
    applyGradient(state);

    // --- Тень карточки ---
    const shadow = state.card_shadow || { enabled: true, intensity: 35 };
    if (shadow.enabled !== false) {
      const intensity = (shadow.intensity === undefined ? 35 : shadow.intensity) / 100;
      card.style.boxShadow = `0 4px 24px rgba(0,0,0,${intensity.toFixed(2)})`;
    } else {
      card.style.boxShadow = 'none';
    }

    // --- Gap между названием команды и счётом ---
    const scoreGap = (state.score_gap === undefined ? 2 : state.score_gap) + 'px';
    document.getElementById('teamsGrid').style.columnGap = scoreGap;

    // --- Портрет (позиция, фон иконки) ---
    const portrait = state.portrait || { side: 'left', gap: 0 };
    card.classList.toggle('portrait-right', portrait.side === 'right');
    const portraitCol = document.getElementById('portraitCol');
    const gap = Number(portrait.gap) || 0;
    portraitCol.style.margin = `0 ${gap}px`;

    const istyle = state.icon_style || { background: true, color: '#000000', opacity: 0.35 };
    portraitCol.style.backgroundColor = istyle.background
      ? hexToRgba(istyle.color || '#000000', istyle.opacity)
      : 'transparent';

    // --- Плашка убийцы/игрока ---
    const img = document.getElementById('portraitImg');
    const placeholder = document.getElementById('portraitPlaceholder');
    const iconFile = state.active_killer_icon;
    if (iconFile) {
      img.src = iconUrl(state, iconFile);
      img.style.display = '';
      placeholder.style.display = 'none';
    } else {
      img.style.display = 'none';
      placeholder.style.display = '';
    }
    applyPortraitScale(state);

    // Убийца / игрок / команда
    const ov = state.portrait_overlay || {};
    let teamLine = '';
    if (ov.show_team) {
      teamLine = ov.team_custom || state.active_team_display || '';
    }
    applyPortraitOverlay(state,
      state.active_killer_name || '',
      state.active_player || '',
      teamLine
    );

    // --- Заголовок турнира ---
    const headerEl = document.getElementById('header');
    headerEl.textContent = state.tournament || '\\u00A0';
    headerEl.style.fontSize = Math.round(13 * scaleOf(state, 'tournament')) + 'px';
    headerEl.style.fontWeight = '800';

    // --- Строка Бо/Сет (+ переигровка) ---
    const formatEl = document.getElementById('formatLabel');
    formatEl.textContent = formatLabel(state);
    formatEl.style.fontSize = Math.round(12 * scaleOf(state, 'format')) + 'px';

    // --- Команды и счёт ---
    const grid = document.getElementById('teamsGrid');
    grid.innerHTML = '';
    const teamScale = scaleOf(state, 'teams');
    ['a', 'b'].forEach(side => {
      const team = state.teams[side];
      const nameDiv = document.createElement('div');
      nameDiv.className = 'team-name';
      nameDiv.style.fontSize = Math.round(15 * teamScale) + 'px';
      if (team.use_color !== false) {
        const dot = document.createElement('span');
        dot.className = 'team-dot';
        dot.style.background = team.color;
        nameDiv.appendChild(dot);
      }
      nameDiv.appendChild(document.createTextNode(team.name));

      const scoreDiv = document.createElement('div');
      scoreDiv.className = 'team-score';
      scoreDiv.style.fontSize = Math.round(18 * teamScale) + 'px';
      scoreDiv.textContent = side === 'a' ? d.score_a : d.score_b;

      grid.appendChild(nameDiv);
      grid.appendChild(scoreDiv);
    });

    // --- Плашка ВИНКОН ---
    const winconPlate = document.getElementById('winconPlate');
    const wcScale = scaleOf(state, 'wincon');
    if (state.wincon_text) {
      winconPlate.style.display = '';
      const winconLabelEl = document.getElementById('winconLabel');
      const winconValueEl = document.getElementById('winconValue');
      winconLabelEl.textContent = state.wincon_label;
      winconLabelEl.style.fontSize = Math.round(10 * wcScale) + 'px';
      winconValueEl.textContent = state.wincon_text;
      winconValueEl.style.fontSize = Math.round(13 * wcScale) + 'px';

      const wc = state.wincon_style || {};
      const wSide = state.wincon_side;
      const diamondColor = (wc.diamond_use_team_color !== false)
        ? ((state.teams[wSide] || {}).color || '#888888')
        : (wc.diamond_color || '#888888');
      const diamondEl = document.getElementById('winconDiamond');
      diamondEl.style.background = diamondColor;
      diamondEl.style.display = (wc.diamond_visible === false) ? 'none' : '';
      const borderOpacity = wc.border_opacity === undefined ? 0.18 : wc.border_opacity;
      winconPlate.style.borderColor = hexToRgba(wc.border_color || '#ffffff', borderOpacity);

      const fillColor = wc.fill_color || '#ffffff';
      const fillOpacity = wc.fill_opacity === undefined ? 0.04 : wc.fill_opacity;
      winconPlate.style.backgroundColor = hexToRgba(fillColor, fillOpacity);
    } else {
      winconPlate.style.display = 'none';
    }

    // --- Нижняя плашка ---
    const rotPlate = document.getElementById('rotationPlate');
    const plateHidden = state.rotation_plate_hidden;
    rotPlate.style.display = plateHidden ? 'none' : '';
    if (!plateHidden) {
      const rotHeight = state.rotation_height || 46;
      buildRotationSlides(state, rotHeight);
    }
  }
  // Режим ВИНСТРИК
  // ==================================================================

  let wrTimer = null;
  let wrShowingPB = false;

  function renderWinstreak(state) {
    // Сбрасываем всё что могли оставить другие режимы
    const _header = document.getElementById('header');
    const _formatLabel = document.getElementById('formatLabel');
    const _teamsGrid = document.getElementById('teamsGrid');
    const _rightCol = document.getElementById('rightCol');
    _header.style.display = '';
    _formatLabel.style.display = '';
    document.getElementById('portraitPlayer').style.display = '';
    _teamsGrid.style.display = '';
    _teamsGrid.style.flexDirection = '';
    _teamsGrid.style.justifyContent = '';
    _teamsGrid.style.flex = '';
    _teamsGrid.style.marginTop = '';
    _teamsGrid.style.columnGap = '';
    _teamsGrid.style.alignItems = '';
    _teamsGrid.style.gridTemplateColumns = 'max-content max-content';
    _rightCol.style.justifyContent = '';
    _rightCol.style.paddingLeft = '';

    if (state.no_streak) {
      // Нет активного стрика — показываем пустую карточку
      document.getElementById('portraitImg').style.display = 'none';
      document.getElementById('portraitPlaceholder').style.display = '';
      document.getElementById('portraitOverlay').style.display = 'none';
      document.getElementById('header').textContent = '—';
      document.getElementById('formatLabel').textContent = '';
      document.getElementById('teamsGrid').innerHTML = '';
      document.getElementById('winconPlate').style.display = 'none';
      document.getElementById('rotationPlate').style.display = 'none';
      return;
    }

    const card = document.getElementById('card');
    const bg = state.background || { color: '#000000', opacity: 0.5, image: '', image_opacity: 1 };
    const inheritBg = !!state.icon_inherit_card_bg;
    const colorRgba = hexToRgba(bg.color, bg.opacity);

    const bgImageEl = document.getElementById('bgImage');
    const bgColorEl = document.getElementById('bgColor');
    const rightColSc = document.getElementById('rightCol');

    if (bg.image) {
      bgImageEl.style.backgroundImage = `url('${bgImageUrl(bg.image)}')`;
      bgImageEl.style.opacity = bg.image_opacity === undefined ? 1 : bg.image_opacity;
      if (state.bg_image_cover_portrait) {
        bgImageEl.style.left = '0'; bgImageEl.style.right = '0';
        bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
      } else {
        const _isRight = document.getElementById('card').classList.contains('portrait-right');
        if (_isRight) { bgImageEl.style.left = '0'; bgImageEl.style.right = '145px'; }
        else           { bgImageEl.style.left = '145px'; bgImageEl.style.right = '0'; }
        bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
      }
    } else {
      bgImageEl.style.backgroundImage = 'none';
      bgImageEl.style.opacity = 0;
      bgImageEl.style.left = '0'; bgImageEl.style.right = '0';
      bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
    }

    if (inheritBg) {
      bgColorEl.style.display = '';
      bgColorEl.style.backgroundColor = colorRgba;
      rightColSc.style.backgroundColor = 'transparent';
    } else {
      bgColorEl.style.display = 'none';
      rightColSc.style.backgroundColor = colorRgba;
    }
    applyGradient(state);

    const shadow = state.card_shadow || { enabled: true, intensity: 35 };
    card.style.boxShadow = shadow.enabled !== false
      ? `0 4px 24px rgba(0,0,0,${((shadow.intensity || 35) / 100).toFixed(2)})`
      : 'none';

    // Портрет
    const portrait = state.portrait || { side: 'left', gap: 0 };
    card.classList.toggle('portrait-right', portrait.side === 'right');
    const portraitCol = document.getElementById('portraitCol');
    portraitCol.style.margin = `0 ${Number(portrait.gap) || 0}px`;

    const istyle = state.icon_style || { background: true, color: '#000000', opacity: 0.35 };
    portraitCol.style.backgroundColor = istyle.background
      ? hexToRgba(istyle.color || '#000000', istyle.opacity)
      : 'transparent';

    // Нет плашки с именем/ником под портретом в режиме винстрика
    document.getElementById('portraitOverlay').style.display = 'none';
    // Восстанавливаем grid если до этого был режим Скримов
    document.getElementById('teamsGrid').style.display = 'none';
    document.getElementById('teamsGrid').style.gridTemplateColumns = 'max-content max-content';

    const img = document.getElementById('portraitImg');
    const placeholder = document.getElementById('portraitPlaceholder');
    const iconFile = state.active_killer_icon;
    if (iconFile) {
      img.src = iconUrl(state, iconFile);
      img.style.display = '';
      placeholder.style.display = 'none';
    } else {
      img.style.display = 'none';
      placeholder.style.display = '';
    }
    applyPortraitScale(state);

    // Правая колонка — восстанавливаем display если ранее скрывали
    document.getElementById('rotationPlate').style.display = '';

    // Название стрика (вместо заголовка турнира)
    const ts = state.ws_text_scale || {};
    const headerEl = document.getElementById('header');
    headerEl.textContent = state.streak_name || '\\u00A0';
    headerEl.style.fontSize = Math.round(13 * (ts.name || 1)) + 'px';

    // formatLabel скрываем — killer+score идут в teamsGrid
    const formatEl = document.getElementById('formatLabel');
    formatEl.textContent = '';
    formatEl.style.display = 'none';
    // Убийца + счёт — в grid с gap (как команды в турнире), для score_gap
    const teamsGridWs = document.getElementById('teamsGrid');
    teamsGridWs.innerHTML = '';
    teamsGridWs.style.display = 'flex';
    teamsGridWs.style.flexDirection = 'row';
    teamsGridWs.style.alignItems = 'center';
    teamsGridWs.style.marginTop = '6px';
    teamsGridWs.style.gridTemplateColumns = '';
    teamsGridWs.style.columnGap = '';

    const nameDiv = document.createElement('div');
    nameDiv.style.fontSize = Math.round(20 * (ts.killer || 1)) + 'px';
    nameDiv.style.fontWeight = '800';
    nameDiv.textContent = state.killer_display || '\\u00A0';
    teamsGridWs.appendChild(nameDiv);

    const scoreDiv = document.createElement('div');
    scoreDiv.style.fontSize = Math.round(20 * (ts.killer || 1)) + 'px';
    scoreDiv.style.fontWeight = '800';
    scoreDiv.style.fontVariantNumeric = 'tabular-nums';
    // Всегда минимум 25px gap — через margin-left
    const wsGap = Math.max(14, state.score_gap === undefined ? 14 : Number(state.score_gap));
    scoreDiv.style.marginLeft = wsGap + 'px';
    scoreDiv.textContent = String(state.current_score);
    teamsGridWs.appendChild(scoreDiv);

    // Плашка WR / PB (вместо Wincon)
    const winconPlate = document.getElementById('winconPlate');
    winconPlate.style.display = '';

    const wsSt = state.ws_style || {};
    const borderOpacity = wsSt.wr_border_opacity === undefined ? 0.18 : wsSt.wr_border_opacity;
    winconPlate.style.borderColor = hexToRgba(wsSt.wr_border_color || '#ffffff', borderOpacity);
    const fillOpacity = wsSt.wr_fill_opacity === undefined ? 0.04 : wsSt.wr_fill_opacity;
    winconPlate.style.backgroundColor = hexToRgba(wsSt.wr_fill_color || '#ffffff', fillOpacity);
    document.getElementById('winconDiamond').style.display = 'none';

    const wrScale = ts.wr || 1;
    const labelEl = document.getElementById('winconLabel');
    const valueEl = document.getElementById('winconValue');
    labelEl.style.fontSize = Math.round(10 * wrScale) + 'px';
    valueEl.style.fontSize = Math.round(13 * wrScale) + 'px';

    buildWrRotation(state);

    // Нижняя плашка — комментарии
    const rotPlate = document.getElementById('rotationPlate');
    const wsHidden = state.rotation_plate_hidden || state.rotation_plate_hidden_ws_only;
    rotPlate.style.display = wsHidden ? 'none' : '';
    if (!wsHidden) {
      const rotHeight = state.rotation_height || 46;
      buildRotationSlides(state, rotHeight);
    }
  }

  // ==================================================================
  // Режим СКРИМЫ / ПАГИ
  // ==================================================================

  function renderScrims(state) {
    const card = document.getElementById('card');

    // --- Полный сброс стилей от других режимов ---
    document.getElementById('header').style.display = '';
    document.getElementById('formatLabel').style.display = '';
    document.getElementById('teamsGrid').style.gridTemplateColumns = '';
    document.getElementById('teamsGrid').style.columnGap = '';
    document.getElementById('winconDiamond').style.display = '';
    const fmtEl2 = document.getElementById('formatLabel');
    fmtEl2.style.fontWeight = '';
    fmtEl2.style.fontSize = '';
    fmtEl2.style.opacity = '';

    const bg = state.background || { color: '#000000', opacity: 0.5, image: '', image_opacity: 1 };
    const inheritBg = !!state.icon_inherit_card_bg;
    const colorRgba = hexToRgba(bg.color, bg.opacity);

    const bgImageEl = document.getElementById('bgImage');
    const bgColorEl = document.getElementById('bgColor');
    const rightCol = document.getElementById('rightCol');
    if (bg.image) {
      bgImageEl.style.backgroundImage = `url('${bgImageUrl(bg.image)}')`;
      bgImageEl.style.opacity = bg.image_opacity === undefined ? 1 : bg.image_opacity;
      if (state.bg_image_cover_portrait) {
        bgImageEl.style.left = '0'; bgImageEl.style.right = '0';
        bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
      } else {
        const _isRight = document.getElementById('card').classList.contains('portrait-right');
        if (_isRight) { bgImageEl.style.left = '0'; bgImageEl.style.right = '145px'; }
        else           { bgImageEl.style.left = '145px'; bgImageEl.style.right = '0'; }
        bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
      }
    } else {
      bgImageEl.style.backgroundImage = 'none';
      bgImageEl.style.opacity = 0;
      bgImageEl.style.left = '0'; bgImageEl.style.right = '0';
      bgImageEl.style.top = '0'; bgImageEl.style.bottom = '0';
    }
    if (inheritBg) {
      // Фон на весь card через bg-color слой
      bgColorEl.style.display = '';
      bgColorEl.style.backgroundColor = colorRgba;
      rightCol.style.backgroundColor = 'transparent';
    } else {
      // Фон только на right-col через background-color (под контентом)
      bgColorEl.style.display = 'none';
      rightCol.style.backgroundColor = colorRgba;
    }
    applyGradient(state);

    const shadow = state.card_shadow || { enabled: true, intensity: 35 };
    card.style.boxShadow = shadow.enabled !== false
      ? `0 4px 24px rgba(0,0,0,${((shadow.intensity || 35) / 100).toFixed(2)})`
      : 'none';

    // --- Портрет ---
    const portrait = state.portrait || { side: 'left', gap: 0 };
    card.classList.toggle('portrait-right', portrait.side === 'right');
    const portraitCol = document.getElementById('portraitCol');
    portraitCol.style.margin = `0 ${Number(portrait.gap) || 0}px`;

    const istyle = state.icon_style || { background: true, color: '#000000', opacity: 0.35 };
    portraitCol.style.backgroundColor = istyle.background
      ? hexToRgba(istyle.color || '#000000', istyle.opacity)
      : 'transparent';

    const img = document.getElementById('portraitImg');
    const placeholder = document.getElementById('portraitPlaceholder');
    if (state.active_killer_icon) {
      img.src = iconUrl(state, state.active_killer_icon);
      img.style.display = '';
      placeholder.style.display = 'none';
    } else {
      img.style.display = 'none';
      placeholder.style.display = '';
    }
    applyPortraitScale(state);

    // Плашка под портретом
    if (state.show_overlay !== false && state.killer_display) {
      document.getElementById('portraitOverlay').style.display = '';
      applyPortraitOverlay(state, state.killer_display, '', '');
    } else {
      document.getElementById('portraitOverlay').style.display = 'none';
    }

    // --- Правая колонка ---
    document.getElementById('winconPlate').style.display = 'none';
    document.getElementById('rotationPlate').style.display = '';

    // Убираем header и formatLabel — не нужны в скримах
    const headerEl = document.getElementById('header');
    headerEl.textContent = '';
    headerEl.style.display = 'none';
    const formatEl = document.getElementById('formatLabel');
    formatEl.textContent = '';
    formatEl.style.display = 'none';

    // right-col: выравнивание по левому краю, никакого центрирования
    const rightColMain = document.getElementById('rightCol');
    rightColMain.style.justifyContent = 'center';
    rightColMain.style.paddingLeft = '0';

    // Три строки: Формат (крупный жирный), Баланс (мелкий), Противник (кнопка)
    const teamsContainer = document.getElementById('teamsGrid');
    teamsContainer.style.display = 'flex';
    teamsContainer.style.flexDirection = 'column';
    teamsContainer.style.justifyContent = 'flex-start';
    teamsContainer.style.flex = '1';
    teamsContainer.style.marginTop = '0';
    teamsContainer.style.alignItems = 'flex-start';
    teamsContainer.style.gridTemplateColumns = '';
    teamsContainer.innerHTML = '';

    const ts = state.scrims_text_scale || {};
    const scaleOf = (key) => ts[key] || 1;
    const ss = state.scrims_style || {};

    // Строка 1: Формат (крупный жирный — как имя убийцы в Винстрике)
    const formatRow = document.createElement('div');
    formatRow.style.fontSize = Math.round(20 * scaleOf('format')) + 'px';
    formatRow.style.fontWeight = '800';
    formatRow.style.lineHeight = '1.2';
    formatRow.style.marginBottom = '4px';
    formatRow.textContent = state.game_format || '\\u00A0';
    teamsContainer.appendChild(formatRow);

    // Строка 2: Баланс/рулсет — "Ruleset: dbdr"
    if (state.balance) {
      const balanceRow = document.createElement('div');
      balanceRow.style.fontSize = Math.round(13 * scaleOf('balance')) + 'px';
      balanceRow.style.opacity = '0.75';
      balanceRow.style.lineHeight = '1.3';
      balanceRow.style.marginBottom = '6px';
      const rulesetLabel = state.language === 'ru' ? 'Рулсет: ' : 'Ruleset: ';
      balanceRow.textContent = rulesetLabel + state.balance;
      teamsContainer.appendChild(balanceRow);
    }

    // Строка 3: Противник (кнопка или обычный текст)
    if (state.opponent) {
      const oppRow = document.createElement('div');
      oppRow.style.fontSize = Math.round(15 * scaleOf('opponent')) + 'px';
      oppRow.style.fontWeight = '600';
      oppRow.style.lineHeight = '1.3';
      if (ss.opponent_border) {
        oppRow.style.display = 'inline-flex';
        oppRow.style.alignItems = 'center';
        oppRow.style.padding = '3px 10px';
        oppRow.style.borderRadius = '8px';
        const bop = ss.opponent_border_opacity === undefined ? 0.18 : ss.opponent_border_opacity;
        oppRow.style.border = `1px solid ${hexToRgba(ss.opponent_border_color || '#ffffff', bop)}`;
        const fop = ss.opponent_fill_opacity === undefined ? 0.04 : ss.opponent_fill_opacity;
        oppRow.style.backgroundColor = hexToRgba(ss.opponent_fill_color || '#ffffff', fop);
      } else {
        oppRow.style.opacity = '0.85';
      }
      oppRow.textContent = state.opponent;
      teamsContainer.appendChild(oppRow);
    }

    // --- Нижняя плашка ---
    const rotPlate = document.getElementById('rotationPlate');
    const scrHidden = state.rotation_plate_hidden || state.rotation_plate_hidden_scrims_only;
    rotPlate.style.display = scrHidden ? 'none' : '';
    if (!scrHidden) {
      buildRotationSlides(state, state.rotation_height || 46);
    }
  }

  function buildWrRotation(state) {
    const labelEl = document.getElementById('winconLabel');
    const valueEl = document.getElementById('winconValue');
    const plate = document.getElementById('winconPlate');

    // Применяем настройки шрифта
    applyWrLabelFont(state.ws_label_font, labelEl, valueEl);

    // Плавный fade при смене WR ↔ PB
    function fadeSwitch(newLabel, newValue) {
      plate.style.transition = 'opacity 0.4s ease';
      plate.style.opacity = '0';
      setTimeout(() => {
        labelEl.textContent = newLabel;
        valueEl.textContent = newValue;
        plate.style.opacity = '1';
      }, 400);
    }

    const showPB = () => fadeSwitch(state.pb_label || 'PB', state.personal_best);
    const showWR = () => fadeSwitch(state.wr_label || 'WR', state.world_record);

    if (wrTimer) { clearInterval(wrTimer); wrTimer = null; }
    wrShowingPB = false;
    // Первый показ без анимации
    plate.style.transition = '';
    plate.style.opacity = '1';
    labelEl.textContent = state.wr_label || 'WR';
    valueEl.textContent = state.world_record;

    wrTimer = setInterval(() => {
      wrShowingPB = !wrShowingPB;
      if (wrShowingPB) showPB(); else showWR();
    }, 5000);
  }

  let commentTimer = null;
  let commentIndex = 0;

  function buildRotationSlides(state, baseHeight) {
    const d = state.derived || {};
    const slides = [];

    ['a', 'b'].forEach(side => {
      const team = (state.teams || {})[side];
      if (!team) return;
      if (team.roster && team.roster.some(p => p && p.name)) {
        slides.push({ title: team.name, rosterData: team.roster, kind: 'roster:' + side, lifetime: 5, wrap: true, isComment: false });
      }
    });

    if (state.show_picks) {
      const activeSet = (state.sets || [])[d.active_set];
      if (activeSet && activeSet.killer &&
          (activeSet.picked_by === 'a' || activeSet.picked_by === 'b')) {
        const pickerTeam = state.teams[activeSet.picked_by];
        const killerName = (activeSet[activeSet.picked_by] || {}).killer_display || activeSet.killer;
        slides.push({ title: pickerTeam.name, badge: state.pick_label, sub: killerName,
                      kind: 'pick', lifetime: 5, wrap: false, isComment: false });
      }
    }

    if (state.show_all_killers && d.sets_configured && (state.tournament_killers || []).length) {
      const list = state.tournament_killers.map((k, i) => `${i + 1}. ${k}`).join('   ');
      slides.push({ title: state.killers_label, sub: list, kind: 'killers', lifetime: 5, wrap: true, isComment: false });
    }

    const currentMode = state.overlay_mode || 'tournament';
    (state.comments || []).forEach((c, i) => {
      if (!c.text || !c.text.trim()) return;
      // Проверяем разрешён ли комментарий для текущего режима
      const modes = c.modes || { tournament: true, winstreak: true, scrims: true };
      if (!modes[currentMode]) return;
      slides.push({ text: c.text, kind: 'comment:' + i, lifetime: c.lifetime || 5, isComment: true });
    });

    const slots = document.getElementById('rotationSlots');

    // Всегда применяем высоту сразу — до проверки кэша
    const targetHeight = (baseHeight || 46);
    slots.style.minHeight = targetHeight + 'px';

    const sig = JSON.stringify(slides.map(s => ({
      title: s.title, badge: s.badge, sub: s.sub, text: s.text, lifetime: s.lifetime,
      roster: s.rosterData ? rosterSignature(s.rosterData) : null,
    })));
    if (slots.dataset.sig === sig) return;
    slots.dataset.sig = sig;

    if (rotationTimer) { clearTimeout(rotationTimer); rotationTimer = null; }
    slots.innerHTML = '';
    rotationIndex = 0;
    slots.style.minHeight = targetHeight + 'px';

    if (!slides.length) return;

    slides.forEach((slide, i) => {
      const el = document.createElement('div');
      el.className = 'rotation-slide' + (i === 0 ? ' active' : '') + (slide.isComment ? ' comment-slide' : '');

      if (slide.isComment) {
        // Комментарий: просто текст с переносом, без заголовка
        const txt = document.createElement('div');
        txt.className = 'comment-text';
        txt.textContent = slide.text;
        el.appendChild(txt);
      } else {
        const titleRow = document.createElement('div');
        titleRow.className = 'rotation-title';
        titleRow.textContent = slide.title;
        if (slide.badge) {
          const badge = document.createElement('span');
          badge.className = 'rotation-pick-badge';
          badge.textContent = slide.badge;
          titleRow.appendChild(badge);
        }
        el.appendChild(titleRow);

        const subRow = document.createElement('div');
        subRow.className = 'rotation-sub' + (slide.wrap ? ' wrap' : '');
        el.appendChild(subRow);

        if (slide.rosterData) {
          renderRoster(subRow, slide.rosterData);
        } else if (slide.sub) {
          subRow.textContent = slide.sub;
        }

        if (slide.wrap) {
          const raf = window.requestAnimationFrame || ((cb) => setTimeout(cb, 0));
          raf(() => fitText(subRow, 8));
        }
      }

      slots.appendChild(el);
    });

    // Подстраиваем высоту под текущий активный слайд
    adjustSlotsHeight(slots, slides, baseHeight || 46);
    scheduleRotation(slots, slides, baseHeight || 46);
  }

  function adjustSlotsHeight(slots, slides, baseHeight) {
    const activeSlide = slides[rotationIndex];
    if (activeSlide && activeSlide.isComment) {
      // Даём браузеру отрендерить текст, потом измеряем
      const raf = window.requestAnimationFrame || ((cb) => setTimeout(cb, 16));
      raf(() => {
        const el = slots.querySelectorAll('.rotation-slide')[rotationIndex];
        if (el) {
          // Временно делаем видимым для измерения
          const prevOpacity = el.style.opacity;
          el.style.opacity = '0';
          el.style.position = 'relative';
          const h = el.scrollHeight;
          el.style.position = '';
          el.style.opacity = prevOpacity;
          slots.style.minHeight = Math.max(baseHeight, h + 4) + 'px';
        }
      });
    } else {
      slots.style.minHeight = baseHeight + 'px';
    }
  }

  function scheduleRotation(slots, slides, baseHeight) {
    if (rotationTimer) { clearTimeout(rotationTimer); rotationTimer = null; }
    if (slides.length <= 1) return;
    const lifetime = (slides[rotationIndex].lifetime || 5) * 1000;
    rotationTimer = setTimeout(() => {
      const els = slots.querySelectorAll('.rotation-slide');
      if (!els.length) return;
      els[rotationIndex].classList.remove('active');
      rotationIndex = (rotationIndex + 1) % els.length;
      els[rotationIndex].classList.add('active');
      adjustSlotsHeight(slots, slides, baseHeight);
      scheduleRotation(slots, slides, baseHeight);
    }, lifetime);
  }

  connect();
</script>
</body>
</html>
"""


def get_widget_html():
    return WIDGET_HTML
