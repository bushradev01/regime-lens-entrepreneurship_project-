import "./styles.css";
import { useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import img1 from "./image1.png";
import img2 from "./image2.png";
import img3 from "./image3.png";
import img4 from "./image4.png";
import logo from "./regime-lens-logo.png";
import { ResponsiveContainer, BarChart, Bar, Cell, XAxis, YAxis, Tooltip, CartesianGrid, ScatterChart, Scatter,
  LineChart, Line, ReferenceArea, PieChart, Pie } from "recharts";

/* ---------- Edit your business content here ---------- */
const AGENTS = [
  ["Mood Finder (Regime Detective)", "Finds which of the three market moods a group of past trading periods belongs to."],
  ["Price Checker (Market Validator)", "Pulls recent prices and checks whether the stock really behaves that way."],
  ["Plain-English Writer (Explanation Agent)", "Turns the numbers into a short, jargon-free explanation."],
  ["Final Judge (Synthesis Agent)", "Compares everything, flags disagreements and sets the final confidence."]];
const PROBLEMS = [
  ["Markets change mood", "Calm weeks turn turbulent fast, and most people only notice after they lose money."],
  ["Pro tools are for pros", "Trading terminals cost thousands a year and speak in jargon beginners cannot use."],
  ["Beginners buy in the storm", "Without a simple signal, new investors react to headlines and fear."]];
const PLANS = [
  ["Explorer", "Free", "Forever free", ["3 market checks per day", "Core stocks", "Plain-English summaries", "Basic market mood"]],
  ["Investor", "Rs. 700", "per month", ["Higher daily usage limits", "More tracked stocks", "Detailed explanations", "Basic downloadable reports", "Limited mood alerts"], true],
  ["Advisor", "Rs. 3,500", "per month", ["Higher analysis limits", "Client-ready reports", "Advanced stock comparisons", "Downloadable reports", "Priority email support"]],
  ["Institution", "Rs. 60,000", "per year (pilot price)", ["University or organization access", "Educational demonstrations", "Multiple user accounts", "Basic institutional reports", "Dedicated onboarding", "Model playground for computer science and related students: test our LSTM and other backend models for study (coming soon)"]]];
const MODELS = [
  ["Attention-BiLSTM Autoencoder", "The main AI brain", "Reads 30 days of a stock's behaviour, like a student reading a month of notes. Attention works like a highlighter on the days that mattered most. It then squeezes the month into 24 numbers and checks it can rebuild the original, which proves the summary kept the important information."],
  ["Forecast head (inside the same network)", "The predictor", "Looks at that summary and predicts the next 5 days: the likely return and how bumpy prices will be."],
  ["PCA (Principal Component Analysis)", "The simplifier", "Shrinks the 24 numbers down to 3, so similar months sit close together and are easy to group."],
  ["Fuzzy C-Means clustering", "The mood sorter", "Sorts every month into three moods, Calm, In-between and Turbulent, and gives a percentage for each, such as 78% Turbulent and 15% In-between."],
  ["Four rule-based agents", "The checkers", "Mood Finder, Price Checker, Plain-English Writer and Final Judge compare the AI with real Yahoo Finance prices and set the final confidence."],
  ["Large language model (hosted by Groq)", "The explainer", "Writes the longer, beginner-friendly explanation when you press EXPLAIN."]];
const GL = { good: "Good", fair: "Fair", weak: "Weak" };
const G = (x, good, fair) => (x >= good ? "good" : x >= fair ? "fair" : "weak");
const FOR = ["Student and first-time investors", "Independent financial advisors", "Finance teachers and universities"];
const ROAD = [["Now", "Mood detection with live price validation"], ["Next", "Alerts when a stock's mood changes"],
  ["Then", "Whole-portfolio mood view"], ["Later", "Mobile app and advisor dashboard"]];
const FAQ = [
  ["Is this investment advice?", "No. Regime Lens explains market conditions in plain language. It never tells you to buy or sell."],
  ["Where does the data come from?", "An AI model learned the moods from years of historical prices. Live checks use recent prices from Yahoo Finance."],
  ["How accurate is it?", "Every result shows a confidence score. When live data disagrees with the AI, we say so and lower the score."]];


/* ---------- Stock categories for the Live Demo dropdown ---------- */
/* The dropdown still uses the backend's ov.tickers list.
   These groups only decide where each available ticker is displayed. */
const STOCK_CATEGORIES = [
  ["Technology", [
    "AAPL", "MSFT", "NVDA", "AVGO", "ADBE", "CRM", "CSCO", "INTC",
    "ORCL", "QCOM", "TXN", "AMAT", "MU", "NOW", "ADSK"
  ]],
  ["Media and Internet", [
    "AMZN", "GOOG", "NFLX", "DIS", "CMCSA", "OMC", "BKNG"
  ]],
  ["Financials", [
    "JPM", "BAC", "C", "PNC", "USB", "SCHW", "BLK", "AXP", "V", "MA",
    "PYPL", "FIS", "GPN", "SPGI", "ICE", "AON", "CB", "ALL", "MET",
    "PGR", "BRK-B", "TD"
  ]],
  ["Healthcare", [
    "JNJ", "PFE", "ABBV", "ABT", "AMGN", "BMY", "CI", "DHR", "DXCM",
    "EW", "ISRG", "MDT", "REGN", "SYK", "TMO", "UNH", "ZTS"
  ]],
  ["Consumer and Retail", [
    "WMT", "COST", "TGT", "HD", "LOW", "DG", "KR", "MCD", "NKE",
    "GM", "ORLY", "KO", "PEP", "PG", "CLX", "KMB", "EL", "MO"
  ]],
  ["Energy", [
    "XOM", "CVX", "COP", "SLB"
  ]],
  ["Utilities", [
    "NEE", "DUK", "SO", "AEP", "EXC", "SRE", "XEL"
  ]],
  ["Industrials", [
    "CAT", "DE", "GE", "HON", "MMM", "LMT", "UPS", "CSX", "WM",
    "ADP"
  ]],
  ["Real Estate", [
    /* Add the three Real Estate tickers here when confirmed from the dataset. */
  ]]
];


/* Full company names shown beside ticker abbreviations in the stock selector. */
const STOCK_NAMES = {
  AAPL: "Apple Inc.", MSFT: "Microsoft Corporation", NVDA: "NVIDIA Corporation", AVGO: "Broadcom Inc.",
  ADBE: "Adobe Inc.", CRM: "Salesforce, Inc.", CSCO: "Cisco Systems, Inc.", INTC: "Intel Corporation",
  ORCL: "Oracle Corporation", QCOM: "QUALCOMM Incorporated", TXN: "Texas Instruments Incorporated", AMAT: "Applied Materials, Inc.",
  MU: "Micron Technology, Inc.", NOW: "ServiceNow, Inc.", ADSK: "Autodesk, Inc.",
  AMZN: "Amazon.com, Inc.", GOOG: "Alphabet Inc. (Class C)", NFLX: "Netflix, Inc.", DIS: "The Walt Disney Company",
  CMCSA: "Comcast Corporation", OMC: "Omnicom Group Inc.", BKNG: "Booking Holdings Inc.",
  JPM: "JPMorgan Chase & Co.", BAC: "Bank of America Corporation", C: "Citigroup Inc.", PNC: "The PNC Financial Services Group",
  USB: "U.S. Bancorp", SCHW: "The Charles Schwab Corporation", BLK: "BlackRock, Inc.", AXP: "American Express Company",
  V: "Visa Inc.", MA: "Mastercard Incorporated", PYPL: "PayPal Holdings, Inc.", FIS: "Fidelity National Information Services",
  GPN: "Global Payments Inc.", SPGI: "S&P Global Inc.", ICE: "Intercontinental Exchange, Inc.", AON: "Aon plc",
  CB: "Chubb Limited", ALL: "The Allstate Corporation", MET: "MetLife, Inc.", PGR: "The Progressive Corporation",
  "BRK-B": "Berkshire Hathaway Inc. (Class B)", TD: "The Toronto-Dominion Bank",
  JNJ: "Johnson & Johnson", PFE: "Pfizer Inc.", ABBV: "AbbVie Inc.", ABT: "Abbott Laboratories", AMGN: "Amgen Inc.",
  BMY: "Bristol Myers Squibb", CI: "The Cigna Group", DHR: "Danaher Corporation", DXCM: "DexCom, Inc.",
  EW: "Edwards Lifesciences Corporation", ISRG: "Intuitive Surgical, Inc.", MDT: "Medtronic plc", REGN: "Regeneron Pharmaceuticals",
  SYK: "Stryker Corporation", TMO: "Thermo Fisher Scientific Inc.", UNH: "UnitedHealth Group Incorporated", ZTS: "Zoetis Inc.",
  WMT: "Walmart Inc.", COST: "Costco Wholesale Corporation", TGT: "Target Corporation", HD: "The Home Depot, Inc.",
  LOW: "Lowe's Companies, Inc.", DG: "Dollar General Corporation", KR: "The Kroger Co.", MCD: "McDonald's Corporation",
  NKE: "NIKE, Inc.", GM: "General Motors Company", ORLY: "O'Reilly Automotive, Inc.", KO: "The Coca-Cola Company",
  PEP: "PepsiCo, Inc.", PG: "The Procter & Gamble Company", CLX: "The Clorox Company", KMB: "Kimberly-Clark Corporation",
  EL: "The Estée Lauder Companies Inc.", MO: "Altria Group, Inc.",
  XOM: "Exxon Mobil Corporation", CVX: "Chevron Corporation", COP: "ConocoPhillips", SLB: "SLB Limited",
  NEE: "NextEra Energy, Inc.", DUK: "Duke Energy Corporation", SO: "The Southern Company", AEP: "American Electric Power",
  EXC: "Exelon Corporation", SRE: "Sempra", XEL: "Xcel Energy Inc.",
  CAT: "Caterpillar Inc.", DE: "Deere & Company", GE: "GE Aerospace", HON: "Honeywell International Inc.",
  MMM: "3M Company", LMT: "Lockheed Martin Corporation", UPS: "United Parcel Service, Inc.", CSX: "CSX Corporation",
  WM: "Waste Management, Inc.", ADP: "Automatic Data Processing, Inc."
};

const COLOR = { CALM_MARKET: "#00A884", TRANSITIONAL_MARKET: "#F08A0C", VOLATILE_MARKET: "#E5384F" };
const WORD = {
  CALM_MARKET: ["Calm", "Prices drift gently. Few surprises."],
  TRANSITIONAL_MARKET: ["In-between", "The mood is shifting and could go either way."],
  VOLATILE_MARKET: ["Turbulent", "Big, fast price swings. Expect surprises."]};
const LABEL = { CALM_MARKET: "Calm (prices move gently)", TRANSITIONAL_MARKET: "In-between (the mood is shifting)", VOLATILE_MARKET: "Turbulent (big, fast price swings)" };
const SHORT = { CALM_MARKET: "Calm (gentle)", TRANSITIONAL_MARKET: "In-between (shifting)", VOLATILE_MARKET: "Turbulent (wild swings)" };
const SKY = {
  CALM_MARKET: "linear-gradient(150deg,#06304fb0,#0a4a6b99 55%,#0a5f66a6)",
  TRANSITIONAL_MARKET: "linear-gradient(150deg,#0a2547b8,#1b3f6ea3 55%,#6b4a1f99)",
  VOLATILE_MARKET: "linear-gradient(150deg,#06122acc,#0d2f63b8 55%,#7a1f3fa6)"};

const pct = (v, d = 1) => (v == null ? "–" : (v * 100).toFixed(d) + "%");
const call = (path, body) =>
  fetch("/api" + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined)
    .then(async (r) => (r.ok ? r.json() : Promise.reject(new Error((await r.json().catch(() => ({}))).detail || "server error " + r.status))));
const tip = { contentStyle: { background: "#fff", border: "1px solid #CBD5DE", borderRadius: 10, fontSize: 13 } };
const ax = { stroke: "#9AA8B6", tick: { fontSize: 12, fill: "#586A7C" } };
const CLOUD = "M24 58a14 14 0 0 1 2-28 18 18 0 0 1 34 6 11 11 0 0 1-2 22z";

function Glyph({ t, className = "glyph" }) {
  const c = COLOR[t];
  if (t === "CALM_MARKET")
    return (<svg viewBox="0 0 80 80" className={className} aria-hidden="true"><circle cx="40" cy="40" r="15" fill={c} />
      {[...Array(8)].map((_, i) => <line key={i} x1="40" y1="11" x2="40" y2="20" stroke={c} strokeWidth="4" strokeLinecap="round" transform={`rotate(${i * 45} 40 40)`} />)}</svg>);
  return (<svg viewBox="0 0 80 80" className={className} aria-hidden="true"><path d={CLOUD} fill={c} />
    {t === "VOLATILE_MARKET" && <path d="M43 44l-9 15h8l-4 13 15-19h-9l5-9z" fill="#fff" />}</svg>);
}
const Cloud = ({ cls }) => <svg viewBox="0 0 80 80" className={"cloud " + cls} aria-hidden="true"><path d={CLOUD} /></svg>;

function useCount(n, ms = 1200) {
  const [v, setV] = useState(0);
  useEffect(() => {
    if (!n) return; let raf, t0;
    const f = (t) => { t0 ??= t; const p = Math.min((t - t0) / ms, 1); setV(Math.round(n * (1 - (1 - p) ** 3))); if (p < 1) raf = requestAnimationFrame(f); };
    raf = requestAnimationFrame(f); return () => cancelAnimationFrame(raf);
  }, [n]);
  return v;
}
const Stat = ({ n, label }) => <div className="stat"><b>{useCount(n).toLocaleString()}</b><span>{label}</span></div>;

function Ring({ value, color }) {
  const C = 2 * Math.PI * 52;
  return (<svg viewBox="0 0 120 120" className="ring" role="img" aria-label={"Confidence " + pct(value, 0)}>
    <circle cx="60" cy="60" r="52" fill="none" stroke="#d6e0e8" strokeWidth="11" />
    <circle cx="60" cy="60" r="52" fill="none" stroke={color} strokeWidth="11" strokeLinecap="round" strokeDasharray={C}
      strokeDashoffset={C * (1 - Math.min(value, 1))} transform="rotate(-90 60 60)" style={{ transition: "stroke-dashoffset 1.2s ease" }} />
    <text x="60" y="67" textAnchor="middle" className="ringtxt">{pct(value, 0)}</text></svg>);
}
const Note = ({ children }) => <p className="plain"><b>Description of graph: </b>{children}</p>;
const DOING = [
  ["Mood Finder (Regime Detective)", "Looking up which of the three moods this stock belongs to and how sure the AI is…"],
  ["Price Checker (Market Validator)", "Downloading real prices from Yahoo Finance and measuring RSI, MACD, ATR and volatility…"],
  ["Plain-English Writer (Explanation Agent)", "Turning the numbers into simple sentences…"],
  ["Final Judge (Synthesis Agent)", "Comparing the AI with real prices and setting the final confidence…"]];
const JOB = ["Decides which mood this stock is in", "Checks the answer against real prices", "Writes it in simple words", "Makes the final call"];
const GLOSS = [
  ["Market mood (regime)", "A label for how a stock has been behaving lately: calm, in-between or turbulent."],
  ["Volatility", "How much a price jumps around from day to day. Higher means a bumpier ride."],
  ["Confidence", "How sure the AI is. It combines the AI's own score with whether real prices agree."],
  ["RSI-14", "A 0 to 100 gauge of recent buying versus selling. Above 70 can mean the price rose too fast, below 30 that it fell too fast."],
  ["MACD", "Compares two moving averages to show momentum. Bullish means upward momentum, bearish means downward."],
  ["ATR", "The typical size of a day's price range, shown as a percentage of the price."],
  ["Bollinger width", "How wide the price channel is. A wide channel means bigger swings."],
  ["Fuzzy membership", "The AI splits its belief, like 78% Turbulent and 15% In-between, instead of forcing one label."],
  ["Max drawdown", "The biggest fall from a recent peak down to a low point."]];
const Working = ({ step }) => (
  <ol className="work" aria-live="polite">{DOING.map(([n, d], i) => <li key={n} className={i < step ? "done" : i === step ? "now" : ""}><b>{n}</b><span>{i < step ? "Done" : i === step ? d : "Waiting"}</span></li>)}</ol>);

/* ---------- Full-page welcome, sign up and log in ---------- */
const USERS_KEY = "regimelens_users";
const SESSION_KEY = "regimelens_session";

const readUsers = () => {
  try {
    return JSON.parse(localStorage.getItem(USERS_KEY) || "[]");
  } catch {
    return [];
  }
};

const saveUsers = (users) => {
  try {
    localStorage.setItem(USERS_KEY, JSON.stringify(users));
  } catch {
    // Browser storage may be unavailable.
  }
};

const readSession = () => {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY));
  } catch {
    return null;
  }
};

const hashPw = async (password) => {
  try {
    const buffer = await crypto.subtle.digest(
      "SHA-256",
      new TextEncoder().encode("regimelens:" + password)
    );
    return [...new Uint8Array(buffer)]
      .map((byte) => byte.toString(16).padStart(2, "0"))
      .join("");
  } catch {
    return btoa(unescape(encodeURIComponent(password)));
  }
};

function AuthPage({ mode, setMode, onDone }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [show, setShow] = useState(false);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const signup = mode === "signup";
  const login = mode === "login";
  const welcome = mode === "welcome";

  const switchTo = (nextMode) => {
    setMode(nextMode);
    setMsg(null);
    setPw("");
    setPw2("");
  };

  const submit = async (event) => {
    event.preventDefault();
    setMsg(null);

    const normalizedEmail = email.trim().toLowerCase();

    if (signup && name.trim().length < 2) {
      return setMsg("Please enter your full name.");
    }
    if (!/^\S+@\S+\.\S+$/.test(normalizedEmail)) {
      return setMsg("Please enter a valid email address.");
    }
    if (pw.length < 6) {
      return setMsg("Your password must be at least 6 characters long.");
    }
    if (signup && pw !== pw2) {
      return setMsg("The two passwords do not match.");
    }

    setBusy(true);

    try {
      const passwordHash = await hashPw(pw);
      const users = readUsers();
      const existingUser = users.find((item) => item.email === normalizedEmail);

      if (signup) {
        if (existingUser) {
          setMsg("An account with this email already exists. Please log in instead.");
          setBusy(false);
          return;
        }

        const newUser = {
          name: name.trim(),
          email: normalizedEmail,
          pw: passwordHash
        };

        users.push(newUser);
        saveUsers(users);
        setBusy(false);
        onDone({ name: newUser.name, email: newUser.email });
        return;
      }

      if (!existingUser) {
        setMsg("No account found with this email. Please sign up first.");
        setBusy(false);
        return;
      }

      if (existingUser.pw !== passwordHash) {
        setMsg("Incorrect password. Please try again.");
        setBusy(false);
        return;
      }

      setBusy(false);
      onDone({ name: existingUser.name, email: normalizedEmail });
    } catch {
      setBusy(false);
      setMsg("Something went wrong. Please try again.");
    }
  };

  return (
    <main className="authpage">
      <div className="auth-bg" aria-hidden="true" />
      <div className="auth-veil" aria-hidden="true" />

      <header className="auth-topbar">
        <a className="auth-brand" href="#welcome" onClick={(event) => {
          event.preventDefault();
          switchTo("welcome");
        }}>
          <img className="brand-logo" src={logo} alt="" /><span className="brand-text"><span className="b1">Regime</span> <span className="b2">Lens</span></span>
        </a>
      </header>

      <div className="auth-stage">
        <section className="auth-copy" aria-label="About Regime Lens">
          <h1>Know if a stock is calm or turbulent before you invest.</h1>
          <p>
            Regime Lens reads years of price history and explains each
            stock's market mood in plain language.
          </p>
          <ul className="auth-moods" aria-label="The three market moods">
            <li style={{ "--c": COLOR.CALM_MARKET }}><i />Calm</li>
            <li style={{ "--c": COLOR.TRANSITIONAL_MARKET }}><i />In-between</li>
            <li style={{ "--c": COLOR.VOLATILE_MARKET }}><i />Turbulent</li>
          </ul>
        </section>

        <section className="auth-card">
          {welcome ? (
            <>
              <h2>Welcome to Regime Lens</h2>
              <p className="auth-card-sub">
                Create a free account to try the live demo, or log in to continue.
              </p>
              <div className="auth-actions">
                <button type="button" className="auth-primary" onClick={() => switchTo("signup")}>
                  Create a free account
                </button>
                <button type="button" className="auth-secondary" onClick={() => switchTo("login")}>
                  Log in
                </button>
              </div>
              <p className="auth-terms">
                Regime Lens explains market conditions for education. It is
                not personalised investment advice.
              </p>
            </>
          ) : (
            <>
              <div className="authtabs" role="tablist" aria-label="Account options">
                <button
                  type="button"
                  role="tab"
                  aria-selected={login}
                  className={login ? "on" : ""}
                  onClick={() => switchTo("login")}
                >
                  Log in
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={signup}
                  className={signup ? "on" : ""}
                  onClick={() => switchTo("signup")}
                >
                  Sign up
                </button>
              </div>

              <h2>{signup ? "Create your account" : "Log in"}</h2>
              <p className="auth-card-sub">
                {signup
                  ? "Start with the free Explorer plan."
                  : "Welcome back. Enter your email and password."}
              </p>

              <form className="auth-form" onSubmit={submit} noValidate>
                {signup && (
                  <label>
                    Full name
                    <input
                      className="tk"
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                      placeholder="Your full name"
                      autoComplete="name"
                    />
                  </label>
                )}

                <label>
                  Email address
                  <input
                    className="tk"
                    type="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                  />
                </label>

                <label>
                  Password
                  <span className="pwrow">
                    <input
                      className="tk"
                      type={show ? "text" : "password"}
                      value={pw}
                      onChange={(event) => setPw(event.target.value)}
                      placeholder={signup ? "At least 6 characters" : "Your password"}
                      autoComplete={signup ? "new-password" : "current-password"}
                    />
                    <button
                      type="button"
                      className="eye"
                      onClick={() => setShow((value) => !value)}
                    >
                      {show ? "Hide" : "Show"}
                    </button>
                  </span>
                </label>

                {signup && (
                  <label>
                    Confirm password
                    <input
                      className="tk"
                      type={show ? "text" : "password"}
                      value={pw2}
                      onChange={(event) => setPw2(event.target.value)}
                      placeholder="Enter your password again"
                      autoComplete="new-password"
                    />
                  </label>
                )}

                {msg && <div className="notice authmsg" role="alert">{msg}</div>}

                <button className="auth-primary auth-submit" type="submit" disabled={busy}>
                  {busy ? "Please wait…" : signup ? "Create account" : "Log in"}
                </button>
              </form>

              <p className="authswitch">
                {signup ? (
                  <>Already have an account? <button type="button" className="lnk" onClick={() => switchTo("login")}>Log in</button></>
                ) : (
                  <>New to Regime Lens? <button type="button" className="lnk" onClick={() => switchTo("signup")}>Create an account</button></>
                )}
              </p>
            </>
          )}
        </section>
      </div>

      <footer className="auth-footer">
        <span>© {new Date().getFullYear()} Regime Lens</span>
        <span>Market moods, explained simply.</span>
      </footer>
    </main>
  );
}


export default function App() {
  const [health, setHealth] = useState(null);
  const [ov, setOv] = useState(null);
  const [cluster, setCluster] = useState(0);
  const [ticker, setTicker] = useState("");
  const [timeline, setTimeline] = useState([]);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [llm, setLlm] = useState("");
  const [llmBusy, setLlmBusy] = useState(false);
  const [err, setErr] = useState("");
  const [dl, setDl] = useState("");
  const [mode, setMode] = useState("today");
  const [date, setDate] = useState("");
  const [mkt, setMkt] = useState([]);
  const [scr, setScr] = useState(null);
  const [fReg, setFReg] = useState("ALL");
  const [fMinConf, setFMinConf] = useState(0);
  const [fMaxConf, setFMaxConf] = useState(1);
  const [fSort, setFSort] = useState("conf");
  const [step, setStep] = useState(0);
  const [notice, setNotice] = useState("");
  const [mc, setMc] = useState(null);
  const [rv, setRv] = useState(null);
  const [stars, setStars] = useState(0);
  const [hover, setHover] = useState(0);
  const [rvName, setRvName] = useState("");
  const [rvText, setRvText] = useState("");
  const [rvMsg, setRvMsg] = useState(null);
  const [rvBusy, setRvBusy] = useState(false);
  const [user, setUser] = useState(readSession);
  const [authView, setAuthView] = useState(() => (readSession() ? null : "welcome")); // welcome | login | signup
  const [confirmOut, setConfirmOut] = useState(false);

  const onAuthDone = (u) => {
    try { localStorage.setItem(SESSION_KEY, JSON.stringify(u)); } catch { /* storage blocked */ }
    setUser(u); setAuthView(null);
    window.scrollTo({ top: 0 });
  };
  const doLogout = () => {
    try { localStorage.removeItem(SESSION_KEY); } catch { /* storage blocked */ }
    setUser(null); setConfirmOut(false); setAuthView("welcome");
    window.scrollTo({ top: 0 }); // back to the main page
  };
  useEffect(() => {
    document.body.style.overflow = authView || confirmOut ? "hidden" : "";
    const onKey = (e) => { if (e.key === "Escape") { setConfirmOut(false); setAuthView(null); } };
    window.addEventListener("keydown", onKey);
    return () => { window.removeEventListener("keydown", onKey); document.body.style.overflow = ""; };
  }, [authView, confirmOut]);

  useEffect(() => {
    Promise.all([call("/health"), call("/overview")]).then(([h, o]) => {
      setHealth(h); setOv(o);
      setCluster(o.clusters.find((c) => c.regime === "CALM_MARKET")?.id ?? 0);
      setTicker(o.tickers.includes("AAPL") ? "AAPL" : o.tickers[0]);
    }).catch(() => setErr("Can't reach the backend. Start it with: uvicorn main:app --reload --port 8000"));
  }, []);
  const valid = !!ov && ov.tickers.includes(ticker);
  useEffect(() => {
    if (valid) call("/timeline?ticker=" + encodeURIComponent(ticker)).then(setTimeline).catch(() => setTimeline([]));
  }, [ticker, valid]);

  useEffect(() => { call("/market-today").then(setMkt).catch(() => {}); }, []);
  useEffect(() => { call("/model-card").then(setMc).catch(() => {}); }, []);
  useEffect(() => { loadReviews(); }, []);
  useEffect(() => { if (!busy) return; setStep(0); const id = setInterval(() => setStep((s) => Math.min(s + 1, 3)), 1400); return () => clearInterval(id); }, [busy]);
  useEffect(() => {
    call("/screener?" + new URLSearchParams({
      regime: fReg,
      min_conf: String(fMinConf),
      max_conf: String(fMaxConf),
      sort: fSort
    }))
      .then(setScr)
      .catch(() => setScr(null));
  }, [fReg, fMinConf, fMaxConf, fSort]);
  const filteredScreenerRows = useMemo(() => {
    if (!scr?.rows) return [];
    return scr.rows.filter((stock) => {
      const confidence = Number(stock.confidence);
      return Number.isFinite(confidence) && confidence >= fMinConf && confidence <= fMaxConf;
    });
  }, [scr, fMinConf, fMaxConf]);
  const run = async (o = {}) => {
    let out = null;
    const tk = o.ticker || ticker;
    setBusy(true); setErr(""); setLlm("");
    try { const res = await call("/diagnose?" + new URLSearchParams({ ticker: tk, ...(mode === "date" && date ? { date } : {}) })); res._q = { ticker: tk, date: mode === "date" && date ? date : null }; setResult(res); out = res; setNotice("");
      setTimeout(() => document.getElementById("result")?.scrollIntoView({ behavior: "smooth", block: "start" }), 80);
    } catch (e) { setErr("The check failed (" + e.message + "). See the backend terminal for details."); }
    setBusy(false);
    return out;
  };
  const explain = async (q) => {
    setLlmBusy(true);
    try { setLlm((await call("/explain", q || r._q)).text); } catch { setLlm("Could not reach the AI explainer."); }
    setLlmBusy(false);
  };

  const sure = (c) => (c >= 0.7 ? "very sure" : c >= 0.5 ? "fairly sure" : "not very sure");
  const download = async (format) => {
    setDl(format);
    try {
      const res = await fetch("/api/report", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...r._q, format, ai_text: llm }) });
      if (!res.ok) throw new Error("server error " + res.status);
      const url = URL.createObjectURL(await res.blob());
      Object.assign(document.createElement("a"), { href: url, download: `RegimeLens_${r.technical.ticker}.${format}` }).click();
      URL.revokeObjectURL(url);
    } catch (e) { setErr("Could not create the report (" + e.message + "). In the backend terminal run: pip install python-docx reportlab"); }
    setDl("");
  };
  const onExplain = () => {
    const cur = mode === "date" && date ? date : null;
    if (!r) return setNotice("Kindly choose a stock and press “Diagnose the market mood” first. Then press EXPLAIN.");
    if (r._q.ticker !== ticker || r._q.date !== cur) return setNotice("You changed the stock or the day. Press “Diagnose the market mood” again, then press EXPLAIN.");
    setNotice("");
    explain(r._q);
  };
  const loadReviews = () => call("/reviews").then(setRv).catch(() => {});
  const submitReview = async () => {
    setRvMsg(null);
    if (!stars) return setRvMsg({ ok: false, t: "Please choose a star rating first." });
    if (rvText.trim().length < 5) return setRvMsg({ ok: false, t: "Please write a few words about your experience." });
    setRvBusy(true);
    try {
      await call("/reviews", { rating: stars, text: rvText, name: rvName });
      setRvMsg({ ok: true, t: "Thank you! Your review has been added." });
      setStars(0); setRvText(""); setRvName(""); loadReviews();
    } catch (e) { setRvMsg({ ok: false, t: String(e.message) }); }
    setRvBusy(false);
  };
  const info = (id) => ov?.clusters.find((c) => c.id === id);
  const reg = (id) => info(id)?.regime;
  const name = (id) => (reg(id) ? WORD[reg(id)][0] : "");
  const mood = result?.regime.regime_type || reg(cluster) || "CALM_MARKET";
  const r = result, type = r?.regime.regime_type, tind = r?.technical.indicators;
  const facts = r ? [`${WORD[type]?.[0]} mood, ${pct(r.diag.confidence, 0)} sure`, tind ? `RSI ${tind.rsi14.toFixed(0)} · MACD ${tind.macd_state} · ATR ${pct(tind.atr_pct)}` : "Used stored history", "Plain-English summary ready", `Final confidence ${pct(r.final.confidence, 0)}`] : [];

  const { yearly, share, last, streak } = useMemo(() => {
    const y = {}, tot = {}; let last = null, streak = 0;
    timeline.forEach((p) => { const k = p.date.slice(0, 4); y[k] ??= { year: k }; y[k][p.cluster] = (y[k][p.cluster] || 0) + 1; tot[p.cluster] = (tot[p.cluster] || 0) + 1; });
    for (let i = timeline.length - 1; i >= 0; i--) { if (last === null) last = timeline[i].cluster; if (timeline[i].cluster !== last) break; streak++; }
    return { yearly: Object.values(y), share: tot, last, streak };
  }, [timeline]);
  const top = Object.entries(share).sort((a, b) => b[1] - a[1])[0];

  if (!user) {
    return (
      <div className="app auth-app" style={{ "--img4": `url(${img4})` }}>
        <AuthPage
          mode={authView || "welcome"}
          setMode={setAuthView}
          onDone={onAuthDone}
        />
      </div>
    );
  }

  return (
    <div className="app" style={{ "--img1": `url(${img1})`, "--img2": `url(${img2})`, "--img3": `url(${img3})`, "--img4": `url(${img4})` }}>
      <nav className="nav">
        <a className="brand" href="#top"><img className="brand-logo" src={logo} alt="" /><span className="brand-text"><span className="b1">Regime</span> <span className="b2">Lens</span></span></a>
        <div>{[["contact", "Contact us"], ["problem", "Problem"], ["how", "How it works"], ["demo", "Live demo"], ["screener", "Screener"], ["insights", "Insights"], ["models", "AI models"], ["words", "Glossary"], ["business", "Business"], ["reviews", "Reviews"]].map(([h, t]) => <a key={h} href={"#" + h}>{t}</a>)}</div>
        <a className="cta" href="#contact">Contact us</a>
        <span className="navauth">
          {user ? (<>
            <span className="hi">Hi, {user.name.split(" ")[0]}</span>
            <button className="ghost sm" onClick={() => setConfirmOut(true)}>Logout</button>
          </>) : (<>
            <button className="ghost sm" onClick={() => setAuthView("login")}>Log in</button>
            <button className="run sm" onClick={() => setAuthView("signup")}>Sign up</button>
          </>)}
        </span>
      </nav>
      {mkt.length > 0 && <div className="mkt"><b>Today's market</b>{mkt.map((m) => <span key={m.name}>{m.name} {m.price.toLocaleString(undefined, { maximumFractionDigits: 2 })} <em className={m.change >= 0 ? "up" : "dn"}>{m.change >= 0 ? "▲" : "▼"} {pct(Math.abs(m.change), 2)}</em></span>)}<small>Live from Yahoo Finance · as of {mkt[0].date}</small></div>}

      <header id="top" className={"hero" + (mood === "VOLATILE_MARKET" ? " storm" : "")}>
        <div className="heroimg" aria-hidden="true" />
        <div className="skies">{Object.keys(SKY).map((k) => <i key={k} style={{ background: SKY[k], opacity: k === mood ? 1 : 0 }} />)}</div>
        <Cloud cls="c1" /><Cloud cls="c2" />
        <div className="wrap hero-in">
          <div>
            <p className="kicker">Market mood intelligence</p>
            <h1>Know the market's <span className="hl">mood</span> before you invest.</h1>
            <p className="sub">Regime Lens uses AI to read years of trading history and tell you, in plain words, whether a stock is in a calm, in-between or turbulent mood.</p>
            <div className="row"><a className="btn solid" href="#demo">Try the live demo</a><a className="btn line" href="#how">See how it works</a></div>
            <div className="stats"><Stat n={ov?.total || 0} label="market periods analysed" /><Stat n={ov?.tickers.length || 0} label="stocks covered" /><Stat n={4} label="AI agents working together" /></div>
          </div>
          <div className="tiles" aria-label="Market moods">
            {ov?.clusters.map((c) => (
              <button key={c.id} className={"tile" + (c.id === cluster ? " on" : "")} style={{ "--c": COLOR[c.regime] }} onClick={() => setCluster(c.id)}>
                <Glyph t={c.regime} className="tg" /><b>{LABEL[c.regime]}</b><span>{WORD[c.regime][1]}</span>
                <em>{pct(c.share, 0)} of history · {pct(c.avg_daily_vol)} daily swing</em>
              </button>))}
          </div>
        </div>
      </header>
      {err && <div className="wrap" style={{ marginTop: 20 }}><div className="err" role="alert">{err}</div></div>}

      <section id="problem" className="s"><div className="wrap">
        <h2>Investing feels like guessing the weather.</h2>
        <p className="lead">Everyone checks the forecast before leaving home. Almost nobody has one for their money.</p>
        <div className="k3">{PROBLEMS.map(([t, d]) => <div key={t}><h3>{t}</h3><p>{d}</p></div>)}</div>
      </div></section>

      <section id="how" className="s alt"><div className="wrap">
        <h2>Four AI helpers, one clear answer.</h2>
        <p className="lead">Each helper does one job. Together they turn thousands of numbers into a simple verdict.</p>
        <div className="flow">{AGENTS.map(([t, d]) => <div key={t}><h3>{t}</h3><p>{d}</p></div>)}</div>
      </div></section>

      <section id="demo" className="s"><div className="wrap">
        <h2>Try it on a real stock.</h2>
        <p className="lead">Choose a stock and a day. The AI tells you if it is Calm, In-between or Turbulent, then checks its answer against real prices.</p>
        <div className="explainbar">
          <button className="explain" onClick={onExplain} disabled={llmBusy || busy}>{llmBusy ? "Writing the explanation…" : busy ? "Diagnosing…" : "EXPLAIN"}</button>
          <span>First choose a stock and press “Diagnose the market mood”. Then press EXPLAIN for a simple-words explanation.</span>
        </div>
        {notice && <div className="notice" role="alert">{notice}</div>}
        {llm && <div className="llm" aria-live="polite"><ReactMarkdown remarkPlugins={[remarkGfm]}>{llm}</ReactMarkdown></div>}
        <div className="guide">{["Choose a day: today or any past date", "Choose a stock from the list", "Press the button, then read the mood, the checks and the explanation"].map((t, i) => <div key={t}><b>{i + 1}</b><span>{t}</span></div>)}</div>
        <div className="demo">
          <div className="ctl">
            <div><h3>1. Which day should we check?</h3>
              <div className="seg"><button className={mode === "today" ? "on" : ""} onClick={() => setMode("today")}>Today (live)</button><button className={mode === "date" ? "on" : ""} onClick={() => setMode("date")}>Pick a date</button></div>
              {mode === "date" && <input className="tk" type="date" value={date} max={new Date().toISOString().slice(0, 10)} onChange={(e) => setDate(e.target.value)} style={{ marginTop: 8 }} aria-label="Date" />}
              <small className="hint">{mode === "today" ? "Uses the latest prices from Yahoo Finance." : "Dates up to April 2025 use the AI's stored results. Later dates use live Yahoo Finance prices."}</small></div>
            <div><h3>2. Which stock?</h3>
              <select className="tk" value={ticker} onChange={(e) => setTicker(e.target.value)} aria-label="Stock ticker">
                {ov && STOCK_CATEGORIES.map(([category, symbols]) => {
                  const available = ov.tickers.filter((t) => symbols.includes(t));
                  return available.length > 0 ? (
                    <optgroup key={category} label={`━━ ${category.toUpperCase()} · ${available.length} COMPANIES ━━`}>
                      {available.map((t) => <option key={t} value={t}>{t} — {STOCK_NAMES[t] || "Company name unavailable"}</option>)}
                    </optgroup>
                  ) : null;
                })}
                {ov && (() => {
                  const categorized = new Set(STOCK_CATEGORIES.flatMap(([, symbols]) => symbols));
                  const uncategorized = ov.tickers.filter((t) => !categorized.has(t));
                  return uncategorized.length > 0 ? (
                    <optgroup label={`━━ OTHER / NOT YET CATEGORIZED · ${uncategorized.length} COMPANIES ━━`}>
                      {uncategorized.map((t) => <option key={t} value={t}>{t} — {STOCK_NAMES[t] || "Company name unavailable"}</option>)}
                    </optgroup>
                  ) : null;
                })()}
              </select>
              {ov && <small className="hint">{ov.tickers.length} stocks available. Open the list and type a letter to jump to it.</small>}
              {ov && !valid && <small className="hint">Choose a ticker from the list.</small>}</div>
            <button className={"run" + (notice ? " nudge" : "")} onClick={run} disabled={busy || !valid || (mode === "date" && !date)}>{busy ? "The agents are working…" : "Diagnose the market mood"}</button>
            <a className="trial" href="#business">3 free trials per day · or purchase a plan to continue</a>
            <small className="hint">{health ? `Connected · ${health.sequences.toLocaleString()} periods loaded` : "Connecting to the backend…"}</small>
          </div>

          <div id="result">
            {busy && <Working step={step} />}
            {!r ? <div className="empty">Your result appears here: a verdict, a confidence score, what each AI helper found, and a chart. The answer is one of: {Object.values(LABEL).join("  ·  ")}.</div> : (<>
              {(() => {
              const d = r.diag, t = r.technical, ind = t.indicators, pv = d.previous, nm = (id) => WORD[reg(id)]?.[0];
              const rsi = ind && (ind.rsi14 > 70 ? "overbought: the price may have risen too fast" : ind.rsi14 < 30 ? "oversold: the price may have fallen too fast" : "balanced, neither overbought nor oversold");
              return (
                <div className="diag">
                  <div className="badge" style={{ "--c": COLOR[type] }}>
                    <small>{d.mode === "historical" ? `Stored AI result for ${d.window[0]} to ${d.window[1]}` : `Live estimate as of ${d.as_of}`}</small>
                    <h3>{LABEL[type]} regime, {pct(d.confidence, 1)} confidence <small className="br">(how sure the AI is)</small></h3>
                    <div className="mix" role="img" aria-label="How the AI splits its belief between the three moods">{ov.clusters.map((c) => <i key={c.id} style={{ width: pct(d.membership[c.id], 1), background: COLOR[c.regime] }} />)}</div>
                    <span>{ov.clusters.map((c) => `${SHORT[c.regime]} ${pct(d.membership[c.id], 1)}`).join("  ·  ")}</span>
                    {pv && <p>Mood change: {nm(pv.cluster)} ({pct(pv.confidence, 0)}) → {WORD[type]?.[0]} ({pct(d.confidence, 0)})</p>}
                    {d.mode === "live" && <p>Method: {t.ticker}'s last 5 days of price swings are bigger than {pct(d.percentile, 0)} of its own past, which maps to this mood.</p>}
                  </div>
                  <div className="cards2">
                    <div className="panel"><h3>Technical check (Price Checker)</h3>
                      <span className={"src " + r.source}>{r.source === "live" ? `● Live from Yahoo Finance · last price ${t.last_date}` : "● Stored history (Yahoo Finance did not answer)"}</span>
                      {ind ? <ul className="kv">
                        <li><b>RSI-14:</b> {ind.rsi14.toFixed(1)}, {rsi}</li>
                        <li><b>MACD:</b> {ind.macd_state} trend momentum</li>
                        <li><b>ATR:</b> {pct(ind.atr_pct)} of the price is the typical daily range</li>
                        <li><b>Bollinger width:</b> {pct(ind.bollinger_width)} (how wide the price channel is)</li>
                        <li><b>30-day yearly volatility:</b> {pct(ind.annual_vol_30d, 0)}. <b>Worst drop:</b> {pct(ind.max_drawdown_30d, 1)}</li>
                        <li><b>Latest close:</b> {t.last_close.toFixed(2)} on {t.last_date} ({t.day_change >= 0 ? "up" : "down"} {pct(Math.abs(t.day_change), 2)})</li>
                      </ul> : <p>{t.note || "Live indicators were unavailable."}</p>}
                    </div>
                    <div className="panel">{d.mode === "historical" ? (<><h3>AI forecast vs what really happened</h3>
                      <ul className="kv"><li><b>AI forecast (next 5 days):</b> {pct(d.forecast.ret, 2)} return, {pct(d.forecast.vol, 2)} daily swing</li>
                        <li><b>Real market (next 5 days):</b> {pct(d.realized.ret, 2)} return, {pct(d.realized.vol, 2)} daily swing</li></ul>
                      <p className="note2">The real numbers come from stored historical prices, so you can see how close the AI was.</p></>) : (<><h3>About this live estimate</h3>
                      <p className="note2">This answer is built from Yahoo Finance prices for {d.as_of}. For the AI's own stored result and how it compared with reality, pick a date before April 2025.</p></>)}</div>
                  </div>
                </div>);
            })()}
              <div className="verdict" style={{ "--c": COLOR[type] }}>
                <Ring value={r.final.confidence} color={COLOR[type]} />
                <div>
                  <span className="tag">{{ agrees: "Live data agrees", conflicts: "Live data disagrees", unavailable: "No live check" }[r.final.technical_validation]}</span>
                  <h3>{LABEL[type] ?? "Unclassified"} mood, tested on {r.technical.ticker}</h3>
                  <p>{r.plain}</p>
                </div>
              </div>
              <div className="glance">
                <h3>In simple words</h3>
                <ul>
                  <li><b>Mood (market regime):</b> {LABEL[type]}. {WORD[type]?.[1]}</li>
                  <li><b>How sure are we (confidence)?</b> We are {sure(r.final.confidence)}, about {pct(r.final.confidence, 0)}.</li>
                  <li><b>Does today's market agree?</b> {{ agrees: "Yes, live prices agree with the AI.", conflicts: "No. Live prices behave differently, so we lowered our confidence.", unavailable: "We could not check live prices." }[r.final.technical_validation]}</li>
                  <li><b>Daily price swing (volatility):</b> {r.technical.ticker} moves about {pct(r.technical.current_volatility, 1)} a day. This mood normally moves {pct(r.regime.cluster_volatility, 1)}.</li>
                </ul>
              </div>
              <div className="report">
                <div><h3>Download your report</h3><p>A clear summary with key numbers, a chart and what each AI helper found.</p></div>
                <div className="row">
                  <button className="run" onClick={() => download("pdf")} disabled={!!dl}>{dl === "pdf" ? "Preparing…" : "Download PDF"}</button>
                  <button className="ghost" onClick={() => download("docx")} disabled={!!dl}>{dl === "docx" ? "Preparing…" : "Download Word"}</button>
                </div>
              </div>
              <h3 className="sub">What each AI helper did for {r.technical.ticker}</h3>
              <ol className="steps">
                {r.stories
                  .map(([t, d], i) => <li key={t} style={{ animationDelay: i * 0.35 + "s" }}><div><b>{t}</b><em className="job">{JOB[i]}</em><span className="chip">{facts[i]}</span><span>{d}</span></div></li>)}
              </ol>
              <div className="panel">
                <h3>Does the stock behave the way this mood predicts? (volatility check)</h3>
                <div className="chart"><ResponsiveContainer><LineChart data={r.series.vol}>
                  <CartesianGrid stroke="#D5DEE6" vertical={false} />
                  <XAxis dataKey="date" {...ax} minTickGap={50} /><YAxis {...ax} tickFormatter={(v) => pct(v)} width={50} />
                  <Tooltip {...tip} formatter={(v) => [pct(v, 2), "Daily swing"]} />
                  <ReferenceArea y1={r.band[0]} y2={r.band[1]} fill={COLOR[type]} fillOpacity={0.14} />
                  <Line dataKey="v" stroke={COLOR[type]} strokeWidth={2.5} dot={false} connectNulls />
                </LineChart></ResponsiveContainer></div>
                <Note>The line is how much the price jumps around day to day. The shaded band is the range we expect in a {WORD[type]?.[0].toLowerCase()} mood. Inside the band means the real market agrees with the AI.</Note>
              </div>
            </>)}
          </div>
        </div>
      </div></section>

      <section id="screener" className="s alt"><div className="wrap">
        <h2>Find stocks by mood (market screener)</h2>
        <p className="lead">See which stocks are calm, in-between or turbulent in the AI's latest results. Click a ticker to diagnose it.</p>
        {scr && <div className="scr-tiles">{ov?.clusters.slice().sort((a, b) => a.avg_daily_vol - b.avg_daily_vol).map((c) => <div key={c.id} style={{ "--c": COLOR[c.regime] }}><small>{LABEL[c.regime]}</small><b>{scr.counts[c.regime] || 0} stocks ({pct((scr.counts[c.regime] || 0) / scr.total, 1)})</b></div>)}</div>}
        <div className="filters">
          <label>Mood
            <select value={fReg} onChange={(e) => setFReg(e.target.value)}>
              <option value="ALL">All moods</option>
              {ov?.clusters.map((c) => <option key={c.id} value={c.regime}>{SHORT[c.regime]} only</option>)}
            </select>
          </label>
                   
          <label>
            Confidence: {pct(fMaxConf, 0)}
            <input
              type="range"
              min="0"
              max="1"
              step="0.01"
              value={fMaxConf}
              onChange={(e) => {
                const next = Number(e.target.value);
                setFMaxConf(Math.max(next, fMinConf));
              }}
            />
          </label>
          <label>Sort by
            <select value={fSort} onChange={(e) => setFSort(e.target.value)}>
              <option value="conf">Highest confidence</option>
              <option value="vol">Lowest expected volatility</option>
              <option value="ret">Highest expected 5-day return</option>
            </select>
          </label>
        </div>
        <p className="hint" aria-live="polite">
          Showing {filteredScreenerRows.length} of {scr?.total ?? 0} stocks returned by the screener.
          Confidence range: {pct(fMinConf, 0)}–{pct(fMaxConf, 0)}.
        </p>
        <div className="tbl"><table><thead><tr><th>Ticker</th><th>Mood</th><th>Confidence (how sure)</th><th>AI 5-day return</th><th>AI daily swing (volatility)</th><th>Real daily swing</th></tr></thead>
          <tbody>{filteredScreenerRows.map((x) => <tr key={x.ticker}><td><button className="lnk" onClick={() => { setTicker(x.ticker); setMode("today"); document.getElementById("demo")?.scrollIntoView({ behavior: "smooth" }); }}>{x.ticker}</button></td>
            <td style={{ color: COLOR[x.regime], fontWeight: 700 }}>{SHORT[x.regime]}</td><td>{pct(x.confidence, 1)}</td><td>{pct(x.pred_ret, 2)}</td><td>{pct(x.pred_vol, 2)}</td><td>{pct(x.real_vol, 2)}</td></tr>)}</tbody></table>
          {scr && !filteredScreenerRows.length && <p className="note2">No stocks match these filters. Try widening the confidence range or choosing another mood.</p>}</div>
        <h3 style={{ margin: "36px 0 14px" }}>The three regime types (cluster profiles)</h3>
        <div className="k3">{scr?.taxonomy.slice().sort((a, b) => a.vol - b.vol).map((c) => <div key={c.id} style={{ borderColor: COLOR[c.regime] }}><h3 style={{ color: COLOR[c.regime] }}>{LABEL[c.regime]} regime</h3><p>{WORD[c.regime][1]}</p><p><b>Typical daily swing {pct(c.vol)}</b>, average 5-day return {pct(c.ret, 2)}, {c.n.toLocaleString()} periods.</p></div>)}</div>
      </div></section>

      {ov && <section id="insights" className="s"><div className="wrap">
        <h2>What the AI learned from history.</h2>
        <p className="lead">{ov.total.toLocaleString()} stretches of market history, sorted into three moods.</p>
        <div className="two">
          <div className="panel"><h3>How often each mood happens (regime distribution)</h3>
            <div className="chart donut"><ResponsiveContainer><PieChart>
              <Pie data={ov.clusters.map((c) => ({ ...c, label: SHORT[c.regime] }))} dataKey="sequences" nameKey="label" innerRadius="58%" outerRadius="88%" paddingAngle={3} stroke="none">
                {ov.clusters.map((c) => <Cell key={c.id} fill={COLOR[c.regime]} />)}</Pie>
              <Tooltip {...tip} formatter={(v) => [v.toLocaleString(), "Periods"]} /></PieChart></ResponsiveContainer>
              <b>{ov.total.toLocaleString()}<small>periods</small></b></div>
            <Note>Each slice is one mood. A bigger slice means more past periods looked like that mood.</Note></div>
          <div className="panel"><h3>Every period, plotted (expected risk vs. return)</h3>
            <div className="chart"><ResponsiveContainer><ScatterChart>
              <CartesianGrid stroke="#D5DEE6" />
              <XAxis type="number" dataKey="x" name="Expected swing" {...ax} tickFormatter={(v) => pct(v)} />
              <YAxis type="number" dataKey="y" name="Expected return" {...ax} tickFormatter={(v) => pct(v)} width={50} />
              <Tooltip {...tip} formatter={(v) => pct(v, 2)} cursor={{ strokeDasharray: "3 3" }} />
              {ov.clusters.map((c) => <Scatter key={c.id} name={SHORT[c.regime]} data={ov.points.filter((p) => p.c === c.id)} fill={COLOR[c.regime]} fillOpacity={0.55} isAnimationActive={false} />)}
            </ScatterChart></ResponsiveContainer></div>
            <Note>Each dot is a 30-day stretch. Further right means a bumpier week ahead, higher up means expected gains. Same-colour dots behave alike.</Note></div>
        </div>
        <div className="panel" style={{ marginTop: 24 }}>
          <h3>{ticker || "Stock"} mood history</h3>
          {top && <p className="lead" style={{ margin: "6px 0 16px" }}>{ticker} spent {pct(top[1] / timeline.length, 0)} of its history in a {name(+top[0]).toLowerCase()} mood. Latest reading: <b style={{ color: COLOR[reg(last)] }}>{name(last)}</b>, for {streak} periods in a row.</p>}
          <div className="barcode" role="img" aria-label="Mood over time">{timeline.map((p, i) => <i key={i} style={{ background: COLOR[reg(p.cluster)] }} title={p.date + ": " + name(p.cluster)} />)}</div>
          <div className="bc-axis"><span>{timeline[0]?.date}</span><span>{timeline.at(-1)?.date}</span></div>
          <Note>Each thin stripe is one period, coloured by mood: green calm, amber in-between, red turbulent. Long solid blocks mean the mood stayed put; busy patches mean it kept changing.</Note>
          <h3 style={{ marginTop: 28 }}>Mood mix by year</h3>
          <div className="chart"><ResponsiveContainer><BarChart data={yearly} stackOffset="expand">
            <CartesianGrid stroke="#D5DEE6" vertical={false} /><XAxis dataKey="year" {...ax} /><YAxis {...ax} width={50} tickFormatter={(v) => pct(v, 0)} />
            <Tooltip {...tip} formatter={(v, n) => [v + " periods", name(+n)]} />
            {ov.clusters.map((c) => <Bar key={c.id} dataKey={String(c.id)} stackId="a" fill={COLOR[c.regime]} />)}
          </BarChart></ResponsiveContainer></div>
          <Note>Each bar is one year, split by how much of it was calm, in-between or turbulent. It shows which years were rough.</Note>
        </div>
      </div></section>}

      {mc && (
        <section id="models" className="s"><div className="wrap">
          <h2>The AI models we used.</h2>
          <p className="lead">No finance or computer science background needed. Each model has one job in identifying and explaining market moods.</p>
          <div className="mgrid">{MODELS.map(([t, role, d]) => <div key={t}><small>{role}</small><h3>{t}</h3><p>{d}</p></div>)}</div>
        </div></section>
      )}

      <section id="words" className="s alt"><div className="wrap">
        <h2>Every word, explained simply.</h2>
        <p className="lead">New to investing? Here is what each term on this page means.</p>
        <div className="gloss">{GLOSS.map(([t, d]) => <div key={t}><h3>{t}</h3><p>{d}</p></div>)}</div>
      </div></section>

      <section id="business" className="s"><div className="wrap">
        <h2>A business built on one simple idea.</h2>
        <p className="lead">Make market conditions as easy to read as a weather report.</p>
        <div className="chips big">{FOR.map((f) => <span key={f}>{f}</span>)}</div>
        <div className="planwrap">
          <h3 className="plantitle">Choose your plan.</h3>
          <p className="plansub">Understand market conditions with simple AI-powered insights.</p>
          <small className="hint">Proposed launch pricing in Pakistan</small>
          <div className="plans two">
            {PLANS.map(([n, p, per, f, hot]) => (
              <div key={n} className={"plan" + (hot ? " hot" : "")}>
                <h3>{n}</h3><b>{p}</b><small>{per}</small>
                <ul>{f.map((x) => <li key={x}>{x.replace(" (coming soon)", "")}{x.includes("(coming soon)") && <span className="soon">Coming soon</span>}</li>)}</ul>
              </div>))}
          </div>
        </div>
      </div></section>

      <section className="s alt"><div className="wrap two">
        <div><h2 style={{ fontSize: 34 }}>Roadmap</h2>
          <div className="road">{ROAD.map(([w, t]) => <div key={w}><b>{w}</b><span>{t}</span></div>)}</div></div>
        <div><h2 style={{ fontSize: 34, marginBottom: 14 }}>Questions</h2>
          {FAQ.map(([q, a]) => <details key={q}><summary>{q}</summary><p>{a}</p></details>)}</div>
      </div></section>

      <section id="reviews" className="s"><div className="wrap">
        <h2>Show your experience of Regime Lens.</h2>
        <p className="lead">Tried the demo? Rate it and tell us what you thought. Your review helps us improve.</p>
        <div className="rv">
          <div className="rvform panel">
            <h3>Rate your experience</h3>
            <div className="starpick" role="radiogroup" aria-label="Star rating" onMouseLeave={() => setHover(0)}>
              {[1, 2, 3, 4, 5].map((i) => <button key={i} type="button" role="radio" aria-checked={stars === i} aria-label={`${i} star${i > 1 ? "s" : ""}`} className={i <= (hover || stars) ? "on" : ""} onMouseEnter={() => setHover(i)} onClick={() => setStars(i)}>★</button>)}
              <span>{["Tap a star", "Poor", "Fair", "Good", "Very good", "Excellent"][hover || stars]}</span>
            </div>
            <label>Your name (optional)<input className="tk" maxLength={40} value={rvName} onChange={(e) => setRvName(e.target.value)} placeholder="Anonymous" /></label>
            <label>Your experience<textarea className="tk" rows={5} maxLength={600} value={rvText} onChange={(e) => setRvText(e.target.value)} placeholder="What did you like? What could be better?" /></label>
            <small className="hint">{rvText.length}/600 characters. Please do not share personal information.</small>
            <button className="run" onClick={submitReview} disabled={rvBusy}>{rvBusy ? "Sending…" : "Submit my review"}</button>
            {rvMsg && <div className={rvMsg.ok ? "okmsg" : "notice"} role="alert">{rvMsg.t}</div>}
          </div>
          <div>
            {rv && rv.count > 0 ? (<>
              <div className="rvsum"><b>{rv.average.toFixed(1)}</b>
                <div><span className="stars" aria-label={`${rv.average} out of 5 stars`}>{[1, 2, 3, 4, 5].map((i) => <i key={i} className={i <= Math.round(rv.average) ? "on" : ""}>★</i>)}</span><br /><small>{rv.count} review{rv.count > 1 ? "s" : ""}</small></div>
                <div className="dist">{[5, 4, 3, 2, 1].map((s) => <div key={s}><span>{s}★</span><span className="bar"><i style={{ width: pct(rv.distribution[s] / rv.count, 0) }} /></span><span>{rv.distribution[s]}</span></div>)}</div>
              </div>
              <div className="rvitems">{rv.items.map((x, i) => <div key={i} className="rvitem">
                <header><b>{x.name}</b><span className="stars">{[1, 2, 3, 4, 5].map((k) => <i key={k} className={k <= x.rating ? "on" : ""}>★</i>)}</span><span>{x.date}</span></header>
                <p>{x.text}</p></div>)}</div>
            </>) : <div className="empty">No reviews yet. Be the first to share your experience.</div>}
          </div>
        </div>
      </div></section>

      {/* CONTACT SECTION */}
      <section id="contact" className="s alt"><div className="wrap">
        <h2>Contact us</h2>
        <p className="lead">Have a question about Regime Lens? Get in touch with our project team.</p>
        <div className="k3">
          <div>
            <h3>Email us</h3>
            <p><a href="mailto:regimelens@gmail.com">regimelens@gmail.com</a></p>
          </div>
          <div>
            <h3>Message us on WhatsApp</h3>
            <p><a href="https://wa.me/923001234567" target="_blank" rel="noreferrer">+92 300 1234567</a></p>
          </div>
          <div>
            <h3>Project authors</h3>
            <p>Abiha, Bushra and Khadija</p>
          </div>
        </div>
        
      </div></section>

      <footer className="foot">
        <div className="wrap">
          <b>Regime Lens</b>
          <span>Project authors: Abiha, Bushra and Khadija.</span>
        </div>
      </footer>

      {confirmOut && (
        <div className="modal" role="dialog" aria-modal="true" aria-labelledby="logout-title" onClick={() => setConfirmOut(false)}>
          <div className="mbox" onClick={(e) => e.stopPropagation()}>
            <h3 id="logout-title">Log out?</h3>
            <p>Are you sure you want to logout?</p>
            <div className="row">
              <button className="ghost" onClick={() => setConfirmOut(false)}>No, stay</button>
              <button className="run" onClick={doLogout}>Yes, log out</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

