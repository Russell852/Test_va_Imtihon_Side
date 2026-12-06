// Decorative scenes in the style of docs/design/Dizayn.png. Colors come only from
// tokens (--color-*, --illus-* in styles/tokens.css), so they follow the light/dark theme.
// Purely decorative: hidden from screen readers.
import styles from "./Illustration.module.css";

const c = (name) => `var(--${name})`;

function Plant({ x = 0, y = 0 }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <path d="M22 0 C0 -20 -4 -50 8 -72 C20 -50 26 -25 22 0Z" fill={c("illus-plant")} />
      <path d="M22 0 C42 -22 50 -46 42 -68 C28 -48 20 -25 22 0Z" fill={c("illus-plant-dark")} />
      <path d="M22 0 C14 -30 20 -60 32 -82 C36 -55 32 -25 22 0Z" fill={c("illus-plant")} />
      <rect x="-4" y="-2" width="52" height="10" rx="4" fill={c("illus-pot")} />
      <path d="M0 8 H44 L38 46 H6Z" fill={c("illus-pot")} />
      <path d="M0 8 H44 L43 14 H1Z" fill={c("illus-skin-shade")} opacity="0.5" />
    </g>
  );
}

function Face({ cx, cy, glasses = false }) {
  return (
    <g>
      <circle cx={cx - 28} cy={cy + 4} r="6" fill={c("illus-skin")} />
      <circle cx={cx + 28} cy={cy + 4} r="6" fill={c("illus-skin")} />
      <ellipse cx={cx} cy={cy} rx="28" ry="32" fill={c("illus-skin")} />
      <circle cx={cx - 10} cy={cy + 5} r="2.6" fill={c("illus-hair")} />
      <circle cx={cx + 10} cy={cy + 5} r="2.6" fill={c("illus-hair")} />
      {glasses && (
        <g fill="none" stroke={c("illus-hair")} strokeWidth="2.4">
          <circle cx={cx - 10} cy={cy + 5} r="8.5" />
          <circle cx={cx + 10} cy={cy + 5} r="8.5" />
          <path d={`M${cx - 1.5} ${cy + 4} h3`} />
        </g>
      )}
      <path
        d={`M${cx - 15} ${cy - 6} q6 -4 11 0 M${cx + 4} ${cy - 6} q6 -4 11 0`}
        fill="none"
        stroke={c("illus-hair")}
        strokeWidth="2"
        strokeLinecap="round"
      />
      <path
        d={`M${cx - 8} ${cy + 17} q8 7 16 0`}
        fill="none"
        stroke={c("illus-hair")}
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </g>
  );
}

// Student in a hoodie behind a laptop, a checklist card, a graduation cap and a plant.
export function StudentScene({ className = "" }) {
  const rows = [22, 46, 70];
  return (
    <svg className={`${styles.art} ${className}`} viewBox="0 0 400 260" aria-hidden="true" focusable="false">
      <ellipse cx="230" cy="140" rx="150" ry="115" fill={c("color-primary-soft")} />

      {/* checklist card */}
      <g transform="translate(18 26)">
        <rect width="112" height="94" rx="14" fill={c("illus-paper")} stroke={c("color-border")} strokeWidth="1.5" />
        {rows.map((y, i) => (
          <g key={y}>
            {i < 2 ? (
              <>
                <rect x="14" y={y - 8} width="16" height="16" rx="4" fill={c("color-primary")} />
                <path
                  d={`M18 ${y} l3.5 3.5 6.5 -7`}
                  fill="none"
                  stroke={c("illus-paper")}
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </>
            ) : (
              <rect x="15" y={y - 7} width="14" height="14" rx="4" fill="none" stroke={c("color-primary")} strokeWidth="2" />
            )}
            <rect x="40" y={y - 4} width={i === 2 ? 38 : 56} height="8" rx="4" fill={c("color-border")} />
          </g>
        ))}
      </g>

      {/* graduation cap badge */}
      <g>
        <circle cx="348" cy="52" r="30" fill={c("color-primary")} />
        <path d="M326 50 L348 40 L370 50 L348 60Z" fill={c("color-on-primary")} />
        <path d="M335 55 v9 c0 6 26 6 26 0 v-9 l-13 6Z" fill={c("color-on-primary")} opacity="0.8" />
        <path d="M368 51 v12" stroke={c("illus-accent")} strokeWidth="2" />
        <circle cx="368" cy="65" r="3" fill={c("illus-accent")} />
      </g>

      <Plant x="326" y="198" />

      {/* student */}
      <path d="M150 238 C150 188 178 160 220 160 C262 160 290 188 290 238Z" fill={c("color-primary")} />
      <path d="M190 164 C204 180 236 180 250 164 C240 158 200 158 190 164Z" fill={c("color-primary-dark")} />
      <rect x="210" y="138" width="20" height="26" rx="6" fill={c("illus-skin-shade")} />
      <Face cx={220} cy={112} />
      <path
        d="M191 110 C186 80 204 68 222 68 C246 68 256 86 250 110 C246 96 236 90 224 90 C210 90 200 98 191 110Z"
        fill={c("illus-hair")}
      />
      <path d="M168 204 C172 220 188 226 200 222" fill="none" stroke={c("color-primary")} strokeWidth="18" strokeLinecap="round" />
      <path d="M272 204 C268 220 252 226 240 222" fill="none" stroke={c("color-primary")} strokeWidth="18" strokeLinecap="round" />

      {/* desk, books, laptop */}
      <rect x="56" y="236" width="330" height="12" rx="6" fill={c("illus-desk")} />
      <rect x="82" y="222" width="64" height="14" rx="3" fill={c("color-primary")} />
      <rect x="90" y="208" width="52" height="14" rx="3" fill={c("illus-accent")} />
      <rect x="86" y="194" width="58" height="14" rx="3" fill={c("illus-plant")} />
      <rect x="166" y="168" width="108" height="66" rx="8" fill={c("illus-device")} />
      <circle cx="220" cy="201" r="8" fill={c("illus-device-light")} />
      <rect x="148" y="232" width="144" height="6" rx="3" fill={c("illus-device-light")} />
    </svg>
  );
}

// Teacher with glasses holding a tablet next to a board with a bar chart.
export function TeacherScene({ className = "" }) {
  const bars = [
    [46, 40, "color-primary"],
    [76, 62, "illus-accent"],
    [106, 50, "illus-plant"],
    [136, 82, "color-primary"],
  ];
  return (
    <svg className={`${styles.art} ${className}`} viewBox="0 0 400 260" aria-hidden="true" focusable="false">
      <ellipse cx="205" cy="140" rx="165" ry="112" fill={c("color-primary-soft")} />

      {/* board with a chart */}
      <path d="M80 152 L64 240 M140 152 L156 240" stroke={c("illus-device-light")} strokeWidth="5" strokeLinecap="round" />
      <rect x="22" y="30" width="174" height="124" rx="14" fill={c("illus-paper")} stroke={c("color-border")} strokeWidth="1.5" />
      <rect x="40" y="46" width="72" height="8" rx="4" fill={c("color-border")} />
      {bars.map(([x, h, color]) => (
        <rect key={x} x={x} y={138 - h} width="20" height={h} rx="4" fill={c(color)} />
      ))}
      <rect x="38" y="138" width="142" height="2.5" rx="1" fill={c("color-border")} />
      <path
        d="M56 92 L86 72 L116 84 L148 52"
        fill="none"
        stroke={c("color-primary-dark")}
        strokeWidth="3"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      {[
        [56, 92],
        [86, 72],
        [116, 84],
        [148, 52],
      ].map(([x, y]) => (
        <circle key={x} cx={x} cy={y} r="4" fill={c("illus-paper")} stroke={c("color-primary-dark")} strokeWidth="2.5" />
      ))}

      <Plant x="340" y="200" />

      {/* teacher */}
      <path d="M206 252 C206 198 236 172 276 172 C316 172 346 198 346 252Z" fill={c("color-primary-dark")} />
      <path d="M258 174 L276 210 L294 174Z" fill={c("illus-paper")} />
      <path d="M272 188 h8 l3 26 -7 8 -7 -8Z" fill={c("illus-accent")} />
      <rect x="266" y="148" width="20" height="28" rx="6" fill={c("illus-skin-shade")} />
      <Face cx={276} cy={122} glasses />
      <path
        d="M248 116 C244 88 260 78 277 78 C296 78 306 92 303 116 C298 102 290 98 277 98 C263 98 254 104 248 116Z"
        fill={c("illus-hair")}
      />
      <path d="M236 190 C216 208 220 234 246 238" fill="none" stroke={c("color-primary-dark")} strokeWidth="18" strokeLinecap="round" />
      <g transform="rotate(-10 252 226)">
        <rect x="226" y="196" width="50" height="62" rx="7" fill={c("illus-device")} />
        <rect x="231" y="202" width="40" height="48" rx="3" fill={c("illus-device-light")} />
        <rect x="237" y="210" width="22" height="4" rx="2" fill={c("illus-paper")} />
        <rect x="237" y="220" width="28" height="4" rx="2" fill={c("illus-paper")} />
        <rect x="237" y="230" width="16" height="4" rx="2" fill={c("illus-paper")} />
      </g>
      <circle cx="248" cy="238" r="9" fill={c("illus-skin")} />
    </svg>
  );
}

// Alarm clock for the "Eng yaqin imtihon" banner.
export function AlarmClock({ className = "" }) {
  const ticks = Array.from({ length: 12 }, (_, i) => i * 30);
  return (
    <svg className={`${styles.art} ${className}`} viewBox="0 0 120 124" aria-hidden="true" focusable="false">
      <path d="M36 104 L26 118 M84 104 L94 118" stroke={c("illus-hair")} strokeWidth="6" strokeLinecap="round" />
      <path d="M16 42 A24 24 0 0 1 50 12 Z" fill={c("illus-accent")} />
      <path d="M104 42 A24 24 0 0 0 70 12 Z" fill={c("illus-accent")} />
      <rect x="54" y="8" width="12" height="10" rx="3" fill={c("illus-accent")} />
      <circle cx="60" cy="66" r="46" fill={c("color-primary-dark")} />
      <circle cx="60" cy="66" r="38" fill={c("illus-paper")} />
      {ticks.map((deg) => (
        <rect
          key={deg}
          x="58.5"
          y="31"
          width="3"
          height={deg % 90 === 0 ? 8 : 5}
          rx="1.5"
          fill={c("color-muted")}
          transform={`rotate(${deg} 60 66)`}
        />
      ))}
      <path d="M60 66 V42" stroke={c("illus-hair")} strokeWidth="4" strokeLinecap="round" />
      <path d="M60 66 L78 74" stroke={c("color-primary")} strokeWidth="3.5" strokeLinecap="round" />
      <circle cx="60" cy="66" r="4.5" fill={c("illus-hair")} />
    </svg>
  );
}
