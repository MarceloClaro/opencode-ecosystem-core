import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import manifest from "./narration-manifest.json";

const C = {
  bgTop: "#090d14",
  bgBot: "#101622",
  card: "rgba(20, 26, 36, 0.94)",
  cardHi: "rgba(28, 37, 52, 0.98)",
  border: "#303a4a",
  textPri: "#f2f7fd",
  textMut: "#9aa8ba",
  cyan: "#58a6ff",
  purple: "#a371f7",
  green: "#3fb950",
  amber: "#f0883e",
  pink: "#f778ba",
  red: "#f85149",
};

const FONT_SANS =
  "'DejaVu Sans', 'Liberation Sans', Ubuntu, 'Segoe UI', Roboto, Arial, sans-serif";
const FONT_MONO =
  "'DejaVu Sans Mono', 'Liberation Mono', Consolas, monospace";

const IconCheck: React.FC<{ color?: string; size?: number }> = ({
  color = C.green,
  size = 18,
}) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 20 20"
    fill="none"
    style={{ flexShrink: 0 }}
  >
    <circle cx="10" cy="10" r="9" stroke={color} strokeWidth="2" />
    <path
      d="M6 10.2L8.8 13L14.2 7.2"
      stroke={color}
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

const IconCross: React.FC<{ color?: string; size?: number }> = ({
  color = C.red,
  size = 18,
}) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 20 20"
    fill="none"
    style={{ flexShrink: 0 }}
  >
    <circle cx="10" cy="10" r="9" stroke={color} strokeWidth="2" />
    <path
      d="M6.8 6.8L13.2 13.2M13.2 6.8L6.8 13.2"
      stroke={color}
      strokeWidth="2.2"
      strokeLinecap="round"
    />
  </svg>
);

const BackgroundCanvas: React.FC<{ globalFrame: number }> = ({ globalFrame }) => {
  const drift = globalFrame * 0.35;
  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(165deg, ${C.bgTop} 0%, ${C.bgBot} 100%)`,
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          width: 500,
          height: 500,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(88,166,255,0.14) 0%, transparent 70%)",
          left: -90 + Math.sin(globalFrame / 55) * 36,
          top: -120 + Math.cos(globalFrame / 65) * 28,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 460,
          height: 460,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(163,113,247,0.12) 0%, transparent 70%)",
          right: -70 + Math.cos(globalFrame / 60) * 32,
          bottom: -100 + Math.sin(globalFrame / 50) * 32,
        }}
      />
      <svg
        width="1280"
        height="720"
        style={{ position: "absolute", inset: 0, opacity: 0.14 }}
      >
        <defs>
          <pattern
            id="grid"
            width="64"
            height="64"
            patternUnits="userSpaceOnUse"
            patternTransform={`translate(${drift % 64}, ${(drift * 0.5) % 64})`}
          >
            <path
              d="M 64 0 L 0 0 0 64"
              fill="none"
              stroke="#3b82f6"
              strokeWidth="0.7"
              strokeOpacity="0.4"
            />
          </pattern>
        </defs>
        <rect width="1280" height="720" fill="url(#grid)" />
      </svg>
    </AbsoluteFill>
  );
};

const SceneFrame: React.FC<{
  stepNum: number;
  tag: string;
  tagColor: string;
  title: string;
  caption: string;
  durationInFrames: number;
  children: React.ReactNode;
}> = ({ stepNum, tag, tagColor, title, caption, durationInFrames, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const fadeIn = interpolate(frame, [0, 8], [0, 1], { extrapolateRight: "clamp" });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 8, durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const headerSpring = spring({
    frame,
    fps,
    config: { damping: 18, stiffness: 140 },
  });

  return (
    <AbsoluteFill
      style={{
        opacity: Math.min(fadeIn, fadeOut),
        padding: "26px 48px 18px 48px",
        boxSizing: "border-box",
        fontFamily: FONT_SANS,
        color: C.textPri,
        display: "flex",
        flexDirection: "column",
        gap: 12,
        overflow: "hidden",
      }}
    >
      {/* Row 1: Top bar */}
      <div
        style={{
          flexShrink: 0,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          transform: `translateY(${interpolate(headerSpring, [0, 1], [-10, 0])}px)`,
        }}
      >
        <div
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 10,
            padding: "5px 15px",
            borderRadius: 999,
            background: "rgba(20, 26, 36, 0.92)",
            border: `1.5px solid ${tagColor}`,
            fontSize: 13,
            fontWeight: 700,
            color: tagColor,
            letterSpacing: 0.5,
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: tagColor,
              boxShadow: `0 0 8px ${tagColor}`,
            }}
          />
          {tag}
        </div>
        <div style={{ fontSize: 14, fontWeight: 700, color: C.textMut }}>
          {`0${stepNum} / 07`}
        </div>
      </div>

      {/* Row 2: Title */}
      {title ? (
        <div
          style={{
            flexShrink: 0,
            fontSize: 30,
            fontWeight: 800,
            letterSpacing: -0.4,
            lineHeight: 1.18,
            color: C.textPri,
            transform: `translateY(${interpolate(headerSpring, [0, 1], [8, 0])}px)`,
          }}
        >
          {title}
        </div>
      ) : null}

      {/* Row 3: Scene body (strictly bounded, never overlaps caption) */}
      <div
        style={{
          flex: 1,
          minHeight: 0,
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
        }}
      >
        {children}
      </div>

      {/* Row 4: Dedicated Footer Caption Pill (impossible to collide) */}
      <div
        style={{
          flexShrink: 0,
          display: "flex",
          justifyContent: "center",
          paddingTop: 4,
        }}
      >
        <div
          style={{
            padding: "8px 18px",
            borderRadius: 10,
            background: "rgba(9, 13, 20, 0.9)",
            border: "1px solid rgba(88, 166, 255, 0.38)",
            color: C.textPri,
            fontSize: 14,
            fontWeight: 600,
            lineHeight: 1.3,
            textAlign: "center",
            maxWidth: 1140,
            boxShadow: "0 4px 18px rgba(0,0,0,0.4)",
          }}
        >
          {caption}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------- SCENE 1: HOOK & LIVE KPIS ---------- */
const Scene1Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const kpis = [
    { target: 456, suffix: "", label: "Agentes Roteáveis", color: C.cyan },
    { target: 28, suffix: "", label: "MCPs Conectados", color: C.purple },
    { target: 48, suffix: "", label: "Comandos Slash", color: C.amber },
    { target: 95, suffix: "/95", label: "Testes TDD v4.0", color: C.green },
  ];

  const heroS = spring({ frame, fps, config: { damping: 16 } });

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
        gap: 28,
      }}
    >
      <div
        style={{
          textAlign: "center",
          transform: `scale(${interpolate(heroS, [0, 1], [0.94, 1])})`,
          opacity: heroS,
        }}
      >
        <div
          style={{
            fontSize: 54,
            fontWeight: 900,
            letterSpacing: -1,
            lineHeight: 1.12,
            color: C.textPri,
          }}
        >
          OpenCode Ecosystem{" "}
          <span style={{ color: C.cyan }}>Core</span>
        </div>
        <div
          style={{
            marginTop: 14,
            fontSize: 20,
            color: C.textMut,
            fontWeight: 500,
            maxWidth: 1040,
            lineHeight: 1.35,
          }}
        >
          Da Literatura (Molambudos) e Vídeo IA (Dramaturgo) à Pesquisa Quântica e Lean 4.33.1
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 18,
          width: "100%",
        }}
      >
        {kpis.map((k, i) => {
          const s = spring({ frame: frame - 8 - i * 5, fps, config: { damping: 15 } });
          const val = Math.round(k.target * Math.min(1, Math.max(0, s)));
          return (
            <div
              key={k.label}
              style={{
                background: C.card,
                border: `2px solid ${k.color}`,
                borderRadius: 16,
                padding: "22px 16px",
                textAlign: "center",
                transform: `translateY(${interpolate(s, [0, 1], [22, 0])}px)`,
                opacity: s,
                boxShadow: "0 8px 24px rgba(0,0,0,0.35)",
              }}
            >
              <div
                style={{
                  fontSize: 44,
                  fontWeight: 900,
                  color: k.color,
                  lineHeight: 1.1,
                }}
              >
                {val}
                {k.suffix}
              </div>
              <div
                style={{
                  marginTop: 8,
                  fontSize: 15,
                  fontWeight: 600,
                  color: C.textMut,
                }}
              >
                {k.label}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

/* ---------- SCENE 2: PROBLEM VS CORE ---------- */
const Scene2ProblemVsCore: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const leftItems = [
    "Prompts soltos sem governança nem rastreabilidade",
    "Travamentos por limite de cota (429 / rate limit)",
    "Alucinações sem prova formal ou testes automatizados",
    "Ferramentas isoladas sem memória entre sessões",
  ];
  const rightItems = [
    "Orquestrador MarceloClaro com ciclo cognitivo de 6 fases",
    "Versatilidade real: literatura, vídeo IA, quântica, ciência e código",
    "Roteamento econômico com failover automático multi-provedor",
    "Verificação no kernel Lean 4.33.1 + 95/95 TDD e 28 MCPs ativos",
  ];

  const sL = spring({ frame: frame - 3, fps, config: { damping: 16 } });
  const sR = spring({ frame: frame - 10, fps, config: { damping: 16 } });

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "1fr 1fr",
        gap: 22,
        flex: 1,
        minHeight: 0,
        alignItems: "stretch",
      }}
    >
      <div
        style={{
          background: C.card,
          border: `2px solid ${C.red}`,
          borderRadius: 18,
          padding: "20px 22px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          gap: 10,
          opacity: sL,
          transform: `translateX(${interpolate(sL, [0, 1], [-24, 0])}px)`,
          overflow: "hidden",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            fontSize: 20,
            fontWeight: 800,
            color: C.red,
          }}
        >
          <IconCross color={C.red} size={22} />
          <span>Fluxo Comum com IA</span>
        </div>
        {leftItems.map((it) => (
          <div
            key={it}
            style={{
              background: "rgba(248, 81, 73, 0.08)",
              border: "1px solid rgba(248, 81, 73, 0.25)",
              borderRadius: 10,
              padding: "11px 14px",
              fontSize: 15,
              color: C.textMut,
              lineHeight: 1.32,
              display: "flex",
              alignItems: "center",
              gap: 10,
            }}
          >
            <IconCross color={C.red} size={15} />
            <span>{it}</span>
          </div>
        ))}
      </div>

      <div
        style={{
          background: C.cardHi,
          border: `2px solid ${C.green}`,
          borderRadius: 18,
          padding: "20px 22px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          gap: 10,
          opacity: sR,
          transform: `translateX(${interpolate(sR, [0, 1], [24, 0])}px)`,
          boxShadow: "0 0 28px rgba(63, 185, 80, 0.14)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            fontSize: 20,
            fontWeight: 800,
            color: C.green,
          }}
        >
          <IconCheck color={C.green} size={22} />
          <span>OpenCode Ecosystem Core v4.0.0</span>
        </div>
        {rightItems.map((it) => (
          <div
            key={it}
            style={{
              background: "rgba(63, 185, 80, 0.1)",
              border: "1px solid rgba(63, 185, 80, 0.3)",
              borderRadius: 10,
              padding: "11px 14px",
              fontSize: 15,
              color: C.textPri,
              fontWeight: 500,
              lineHeight: 1.32,
              display: "flex",
              alignItems: "center",
              gap: 10,
            }}
          >
            <IconCheck color={C.green} size={15} />
            <span>{it}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

/* ---------- SCENE 3: ORCHESTRATOR 6 PHASES ---------- */
const Scene3Orchestrator: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const active = Math.floor(frame / 28) % 6;

  const steps = [
    { n: "1. PERCEBER", sub: "Memória HTM + Contexto", c: C.cyan },
    { n: "2. ESPECIFICAR", sub: "Contrato SDD Formal", c: C.purple },
    { n: "3. DELEGAR", sub: "AttentionRouter 4 Cabeças", c: C.amber },
    { n: "4. EXECUTAR", sub: "Blackboard A2A + 28 MCPs", c: C.green },
    { n: "5. VERIFICAR", sub: "Gates TDD + Lean 4.33.1", c: C.cyan },
    { n: "6. REFLETIR", sub: "Reflexion + MetaBus", c: C.pink },
  ];

  return (
    <div
      style={{
        flex: 1,
        minHeight: 0,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        gap: 14,
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 16,
          flex: 1,
          alignContent: "center",
        }}
      >
        {steps.map((st, idx) => {
          const s = spring({ frame: frame - idx * 4, fps, config: { damping: 15 } });
          const isHi = idx === active;
          return (
            <div
              key={st.n}
              style={{
                background: isHi ? C.cardHi : C.card,
                border: `${isHi ? 2.5 : 1.5}px solid ${isHi ? st.c : C.border}`,
                borderRadius: 16,
                padding: "20px 18px",
                transform: `scale(${isHi ? 1.02 : 1}) translateY(${interpolate(s, [0, 1], [16, 0])}px)`,
                opacity: s,
                boxShadow: isHi ? `0 0 22px ${st.c}33` : "none",
              }}
            >
              <div style={{ fontSize: 18, fontWeight: 800, color: st.c }}>
                {st.n}
              </div>
              <div
                style={{
                  marginTop: 8,
                  fontSize: 15,
                  color: C.textPri,
                  fontWeight: 500,
                  lineHeight: 1.3,
                }}
              >
                {st.sub}
              </div>
            </div>
          );
        })}
      </div>
      <div
        style={{
          flexShrink: 0,
          background: C.card,
          border: `1.5px solid ${C.purple}`,
          borderRadius: 12,
          padding: "12px 18px",
          textAlign: "center",
          fontSize: 15,
          fontWeight: 600,
          color: C.textPri,
        }}
      >
        Nenhuma entrega avança sem Spec (SDD), testes verdes (TDD) e registro evolutivo auditável.
      </div>
    </div>
  );
};

/* ---------- SCENE 4: 8 MCP DOMAINS ---------- */
const Scene4McpDomains: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const domains = [
    { name: "Literário | Molambudos", desc: "Literary & KDP PhD | 3 idiomas | Selo editorial", c: C.amber },
    { name: "Gerador de Vídeos IA", desc: "Dramaturgo | Remotion Audit | Dubbing Local", c: C.pink },
    { name: "Polímata & Quântica", desc: "Polymath Labs | Qiskit | Benchmarks Moleculares", c: C.purple },
    { name: "Ciência & PRISMA", desc: "MASWOS | arXiv | OpenAlex | LaTeX", c: C.cyan },
    { name: "Engenharia Reversa", desc: "REA 18 camadas | Recibo SHA-256", c: C.red },
    { name: "Educação BR", desc: "BNCC | CAED / SPAECE | Legislação", c: C.green },
    { name: "Geoprocessamento", desc: "Dados Científicos | Colibri | Colab GPU", c: C.cyan },
    { name: "Jurídico & Infra", desc: "AuxJuris | Web Deploy | Storage | Antigravity", c: C.green },
  ];

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(4, 1fr)",
        gap: 16,
        flex: 1,
        minHeight: 0,
        alignContent: "center",
      }}
    >
      {domains.map((d, idx) => {
        const s = spring({ frame: frame - idx * 3, fps, config: { damping: 15 } });
        return (
          <div
            key={d.name}
            style={{
              background: C.card,
              border: `2px solid ${d.c}`,
              borderRadius: 14,
              padding: "18px 16px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
              minHeight: 130,
              opacity: s,
              transform: `translateY(${interpolate(s, [0, 1], [16, 0])}px)`,
            }}
          >
            <div style={{ fontSize: 17, fontWeight: 800, color: d.c }}>
              {d.name}
            </div>
            <div
              style={{
                fontSize: 14,
                color: C.textMut,
                lineHeight: 1.35,
                marginTop: 8,
              }}
            >
              {d.desc}
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------- SCENE 5: COST ROUTER & FAILOVER ---------- */
const Scene5CostFailover: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const tiers = [
    {
      tier: "TIER 1 | LOCAL / ECONÔMICO",
      models: "LiteRT-LM | Gemini Flash | GPT Mini",
      role: "Triagem, diffs rápidos e checagens contínuas a custo mínimo",
      c: C.green,
    },
    {
      tier: "TIER 2 | RACIOCÍNIO PROFUNDO",
      models: "GPT-5 / Sol / Terra | Claude | Gemini Pro",
      role: "Arquitetura SDD, pesquisa científica e provas formais",
      c: C.cyan,
    },
    {
      tier: "FAILOVER AUTOMÁTICO v2.1.0",
      models: "@azumag/opencode-rate-limit-fallback",
      role: "Detecta 429 / cota esgotada e alterna provedor sem quebrar a sessão",
      c: C.amber,
    },
  ];

  return (
    <div
      style={{
        flex: 1,
        minHeight: 0,
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        gap: 16,
      }}
    >
      {tiers.map((t, i) => {
        const s = spring({ frame: frame - i * 7, fps, config: { damping: 16 } });
        return (
          <div
            key={t.tier}
            style={{
              background: C.cardHi,
              border: `2px solid ${t.c}`,
              borderRadius: 16,
              padding: "18px 22px",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 20,
              opacity: s,
              transform: `translateX(${interpolate(s, [0, 1], [-20, 0])}px)`,
            }}
          >
            <div style={{ flex: 1 }}>
              <div
                style={{
                  fontSize: 14,
                  fontWeight: 800,
                  color: t.c,
                  letterSpacing: 0.5,
                }}
              >
                {t.tier}
              </div>
              <div
                style={{
                  fontSize: 20,
                  fontWeight: 800,
                  color: C.textPri,
                  marginTop: 4,
                }}
              >
                {t.models}
              </div>
            </div>
            <div
              style={{
                flex: 1.05,
                fontSize: 15,
                color: C.textMut,
                lineHeight: 1.35,
              }}
            >
              {t.role}
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------- SCENE 6: UNIVERSAL GAP SOLVER & LEAN 4 ---------- */
const Scene6Lean4: React.FC = () => {
  const frame = useCurrentFrame();
  const lines = [
    "$ lean --version",
    "Lean (version 4.33.1, x86_64-unknown-linux-gnu)",
    "$ python3 -m academic.universal_gap_solver --verify",
    "[GAP]  Mapeando lacuna em evidência primária...",
    "[LEAN] Compilando teorema formal no kernel real...",
    "[OK]   status: lean4_verified | exit_code: 0 | SHA-256 gerado",
  ];

  const charsToShow = Math.floor(frame * 2.4);
  let consumed = 0;

  return (
    <div
      style={{
        flex: 1,
        minHeight: 0,
        display: "grid",
        gridTemplateColumns: "1.32fr 1fr",
        gap: 20,
        alignItems: "stretch",
      }}
    >
      <div
        style={{
          background: "#0b1018",
          border: `2px solid ${C.cyan}`,
          borderRadius: 16,
          padding: "20px 22px",
          fontFamily: FONT_MONO,
          fontSize: 15,
          display: "flex",
          flexDirection: "column",
          gap: 10,
          boxShadow: "0 10px 28px rgba(0,0,0,0.45)",
          overflow: "hidden",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
          <span style={{ width: 11, height: 11, borderRadius: "50%", background: C.red }} />
          <span style={{ width: 11, height: 11, borderRadius: "50%", background: C.amber }} />
          <span style={{ width: 11, height: 11, borderRadius: "50%", background: C.green }} />
          <span style={{ marginLeft: 8, color: C.textMut, fontSize: 12 }}>
            wsl2 | ~/opencode-ecosystem-core
          </span>
        </div>
        {lines.map((ln, idx) => {
          const start = consumed;
          consumed += ln.length + 6;
          const visible = Math.max(0, Math.min(ln.length, charsToShow - start));
          if (visible === 0) return null;
          const color = ln.startsWith("[OK]")
            ? C.green
            : ln.startsWith("$")
            ? C.cyan
            : ln.startsWith("[LEAN]")
            ? C.purple
            : C.textPri;
          return (
            <div key={idx} style={{ color, lineHeight: 1.4, wordBreak: "break-word" }}>
              {ln.slice(0, visible)}
              {visible < ln.length ? (
                <span
                  style={{
                    display: "inline-block",
                    width: 8,
                    height: 15,
                    background: C.cyan,
                    verticalAlign: "middle",
                    marginLeft: 3,
                  }}
                />
              ) : null}
            </div>
          );
        })}
      </div>

      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 14,
          justifyContent: "center",
        }}
      >
        {[
          {
            t: "1. Detecção de Lacunas",
            d: "Varre literatura e identifica hipóteses não fechadas.",
            c: C.cyan,
          },
          {
            t: "2. Formalização em Lean 4",
            d: "Traduz a alegação para prova verificável por máquina.",
            c: C.purple,
          },
          {
            t: "3. Recibo Fail-Closed",
            d: "Só aprova com exit_code 0 e trilha auditável.",
            c: C.green,
          },
        ].map((card) => (
          <div
            key={card.t}
            style={{
              background: C.card,
              border: `1.5px solid ${card.c}`,
              borderRadius: 14,
              padding: "14px 18px",
            }}
          >
            <div style={{ fontSize: 17, fontWeight: 800, color: card.c }}>
              {card.t}
            </div>
            <div style={{ fontSize: 14, color: C.textMut, marginTop: 5, lineHeight: 1.32 }}>
              {card.d}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

/* ---------- SCENE 7: PIPELINE + CTA ---------- */
const Scene7PipelineCta: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const stages = [
    { code: "01", name: "SPEC", desc: "Contrato SDD", c: C.cyan },
    { code: "02", name: "RED", desc: "Teste TDD falha", c: C.red },
    { code: "03", name: "BUILD", desc: "Agentes + MCPs", c: C.purple },
    { code: "04", name: "GREEN", desc: "95/95 TDD v4.0", c: C.green },
    { code: "05", name: "PROOF", desc: "Lean 4 + Recibo", c: C.amber },
  ];

  const ctaS = spring({ frame: frame - 14, fps, config: { damping: 15 } });

  return (
    <div
      style={{
        flex: 1,
        minHeight: 0,
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        gap: 20,
      }}
    >
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 14 }}>
        {stages.map((st, idx) => {
          const s = spring({ frame: frame - idx * 4, fps, config: { damping: 15 } });
          return (
            <div
              key={st.code}
              style={{
                background: C.card,
                border: `2px solid ${st.c}`,
                borderRadius: 14,
                padding: "16px 14px",
                opacity: s,
                transform: `translateY(${interpolate(s, [0, 1], [16, 0])}px)`,
              }}
            >
              <div style={{ fontSize: 13, fontWeight: 800, color: st.c }}>
                {st.code}
              </div>
              <div style={{ fontSize: 20, fontWeight: 900, color: C.textPri, marginTop: 4 }}>
                {st.name}
              </div>
              <div style={{ fontSize: 13, color: C.textMut, marginTop: 6 }}>
                {st.desc}
              </div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          background: C.cardHi,
          border: `2px solid ${C.cyan}`,
          borderRadius: 18,
          padding: "22px 26px",
          textAlign: "center",
          opacity: ctaS,
          transform: `scale(${interpolate(ctaS, [0, 1], [0.96, 1])})`,
          boxShadow: "0 0 32px rgba(88, 166, 255, 0.16)",
        }}
      >
        <div style={{ fontSize: 23, fontWeight: 900, color: C.textPri, lineHeight: 1.25 }}>
          OpenCode Ecosystem Core v4.0.0 - Literatura, Vídeo IA, Quântica e Rigor Formal
        </div>
        <div style={{ marginTop: 8, fontSize: 20, fontWeight: 800, color: C.cyan }}>
          github.com/MarceloClaro/opencode-ecosystem-core
        </div>
        <div style={{ marginTop: 10, fontSize: 14, fontWeight: 700, color: C.green }}>
          456 Agentes | 28 MCPs Ativos | Failover Automático | Lean 4.33.1 | 95/95 TDD v4.0 | MIT
        </div>
      </div>
    </div>
  );
};

const SCENE_CONFIG = [
  { tag: "OPENCODE ECOSYSTEM CORE v4.0.0", color: C.cyan, title: "", Component: Scene1Hook },
  {
    tag: "POR QUE O CORE EXISTE?",
    color: C.purple,
    title: "De Prompts Soltos para Governança Cognitiva",
    Component: Scene2ProblemVsCore,
  },
  {
    tag: "ORQUESTRADOR MARCELOCLARO",
    color: C.cyan,
    title: "Ciclo Cognitivo de 6 Etapas com Auditoria",
    Component: Scene3Orchestrator,
  },
  {
    tag: "VERSATILIDADE MULTI-DOMÍNIO | 28 MCPs",
    color: C.amber,
    title: "Do Literário à Pesquisa Quântica em Um Único Núcleo",
    Component: Scene4McpDomains,
  },
  {
    tag: "ORQUESTRAÇÃO ECONÔMICA",
    color: C.green,
    title: "Roteador de Custo + Failover contra Rate Limits",
    Component: Scene5CostFailover,
  },
  {
    tag: "VERIFICAÇÃO FORMAL REAL",
    color: C.purple,
    title: "Pesquisador Universal de Gaps + Lean 4.33.1",
    Component: Scene6Lean4,
  },
  {
    tag: "PIPELINE AUDITÁVEL",
    color: C.green,
    title: "SDD + TDD + Prova Formal em Código Aberto",
    Component: Scene7PipelineCta,
  },
];

export const CoreExplainer: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));

  let offset = 0;

  return (
    <AbsoluteFill style={{ backgroundColor: C.bgTop }}>
      <BackgroundCanvas globalFrame={frame} />

      {/* Background ambient bed (ducked under voice) */}
      {manifest.hasAudio && (
        <Audio src={staticFile(manifest.ambientFile)} volume={0.16} />
      )}

      {manifest.scenes.map((scene, idx) => {
        const from = offset;
        offset += scene.durationInFrames;
        const cfg = SCENE_CONFIG[idx];
        const Comp = cfg.Component;

        return (
          <Sequence
            key={scene.id}
            from={from}
            durationInFrames={scene.durationInFrames}
          >
            {manifest.hasAudio && (
              <Sequence from={6}>
                <Audio src={staticFile(scene.audioFile)} volume={1.0} />
              </Sequence>
            )}
            <SceneFrame
              stepNum={idx + 1}
              tag={cfg.tag}
              tagColor={cfg.color}
              title={cfg.title}
              caption={scene.caption}
              durationInFrames={scene.durationInFrames}
            >
              <Comp />
            </SceneFrame>
          </Sequence>
        );
      })}

      {/* Bottom progress bar */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 5,
          background: "rgba(255,255,255,0.08)",
        }}
      >
        <div
          style={{
            width: `${progress * 100}%`,
            height: "100%",
            background: "linear-gradient(90deg, #58a6ff 0%, #a371f7 50%, #3fb950 100%)",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
