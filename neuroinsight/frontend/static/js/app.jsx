/**
 * NeuroInsight — React Single-Page Application
 * Compiled in-browser by @babel/standalone. No build step required.
 */
'use strict';

const { useState, useEffect, useRef, useContext, useMemo, createContext } = React;

// =============================================================================
// 0. Bootstrap: redirect /assessment, /report → /#/assessment, /#/report
// (so direct visits to legacy URLs still land on the right SPA route)
// =============================================================================
(function () {
  const p = window.location.pathname;
  if (p !== '/' && p !== '/index.html' && !window.location.hash) {
    window.history.replaceState(null, '', '/#' + p + window.location.search);
  }
})();

// =============================================================================
// 0b. Tiny hash router (replaces react-router-dom — no CDN dependency)
// =============================================================================
function parseHash(hash) {
  const h = (hash || '').replace(/^#/, '') || '/';
  const [path, query] = h.split('?');
  return { path: path || '/', params: new URLSearchParams(query || '') };
}

function useHashRoute() {
  const [route, setRoute] = useState(() => parseHash(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener('hashchange', onChange);
    return () => window.removeEventListener('hashchange', onChange);
  }, []);
  return route;
}

function navigateTo(to) {
  if (window.location.hash === '#' + to) {
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  } else {
    window.location.hash = to;
  }
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

const useNavigate = () => navigateTo;
const useSearchParams = () => [useHashRoute().params];

function Link({ to, children, className, style, ...rest }) {
  const onClick = (e) => { e.preventDefault(); navigateTo(to); };
  return (
    <a href={'#' + to} className={className} style={style} onClick={onClick} {...rest}>
      {children}
    </a>
  );
}

function NavLink({ to, children, className, end }) {
  const route = useHashRoute();
  const here = route.path.split('?')[0];
  const isActive = end ? here === to : (here === to || (to !== '/' && here.startsWith(to)));
  const resolved = typeof className === 'function' ? className({ isActive }) : className;
  return <Link to={to} className={resolved}>{children}</Link>;
}

// =============================================================================
// 1. API helper
// =============================================================================
const API = {
  async post(endpoint, data) {
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    const json = await res.json().catch(() => ({ success: false, error: 'Invalid JSON' }));
    return { ok: res.ok, status: res.status, data: json };
  },
  async get(endpoint) {
    const res = await fetch(endpoint);
    const json = await res.json().catch(() => ({ success: false, error: 'Invalid JSON' }));
    return { ok: res.ok, status: res.status, data: json };
  },
  async upload(endpoint, file, fieldName = 'file') {
    const fd = new FormData();
    fd.append(fieldName, file);
    const res = await fetch(endpoint, { method: 'POST', body: fd });
    const json = await res.json().catch(() => ({ success: false, error: 'Invalid JSON' }));
    return { ok: res.ok, status: res.status, data: json };
  },
};

// =============================================================================
// 2. Toast notifications
// =============================================================================
const ToastContext = createContext({ show: () => {} });

function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const colors = { success: '#28a745', error: '#dc3545', warning: '#ffc107', info: '#1a73e8' };
  const show = (message, type = 'info', duration = 4000) => {
    const id = Date.now() + Math.random();
    setToasts((ts) => [...ts, { id, message, type }]);
    setTimeout(() => setToasts((ts) => ts.filter((t) => t.id !== id)), duration);
  };
  return (
    <ToastContext.Provider value={{ show }}>
      {children}
      <div style={{
        position: 'fixed', bottom: 24, right: 24, zIndex: 9999,
        display: 'flex', flexDirection: 'column', gap: 8,
      }}>
        {toasts.map((t) => (
          <div key={t.id} style={{
            background: colors[t.type] || colors.info, color: '#fff',
            padding: '12px 20px', borderRadius: 8, fontSize: 14, fontWeight: 500,
            boxShadow: '0 4px 16px rgba(0,0,0,.2)', maxWidth: 360,
          }}>{t.message}</div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
const useToast = () => useContext(ToastContext);

// =============================================================================
// 3. Theme (light/dark) — persisted in localStorage
// =============================================================================
const ThemeContext = createContext({ theme: 'light', toggle: () => {} });

function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => {
    try { return localStorage.getItem('neuroinsight_theme') || 'light'; }
    catch (e) { return 'light'; }
  });
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try { localStorage.setItem('neuroinsight_theme', theme); } catch (e) {}
  }, [theme]);
  const toggle = () => setTheme((t) => (t === 'light' ? 'dark' : 'light'));
  return <ThemeContext.Provider value={{ theme, toggle }}>{children}</ThemeContext.Provider>;
}
const useTheme = () => useContext(ThemeContext);

function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const isDark = theme === 'dark';
  return (
    <button className="theme-toggle" onClick={toggle}
      aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
      title={isDark ? 'Light mode' : 'Dark mode'}>
      {isDark ? (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="5"></circle>
          <line x1="12" y1="1" x2="12" y2="3"></line>
          <line x1="12" y1="21" x2="12" y2="23"></line>
          <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
          <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
          <line x1="1" y1="12" x2="3" y2="12"></line>
          <line x1="21" y1="12" x2="23" y2="12"></line>
          <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line>
          <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>
        </svg>
      ) : (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>
        </svg>
      )}
    </button>
  );
}

// =============================================================================
// 4. Layout — Navbar + Footer
// =============================================================================
function BrandLogo({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="16" cy="16" r="15" stroke="#1a73e8" strokeWidth="2" />
      <path d="M8 16 Q12 8 16 16 Q20 24 24 16" stroke="#1a73e8" strokeWidth="2.5" fill="none" strokeLinecap="round" />
      <circle cx="16" cy="16" r="3" fill="#1a73e8" />
    </svg>
  );
}

function Navbar() {
  return (
    <nav className="navbar no-print">
      <div className="nav-container">
        <div className="nav-brand">
          <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 8, textDecoration: 'none' }}>
            <BrandLogo size={32} />
            <span className="brand-name">NeuroInsight</span>
          </Link>
        </div>
        <div className="nav-links">
          <NavLink to="/" end className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>Home</NavLink>
          <NavLink to="/assessment" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>Assessment</NavLink>
          <NavLink to="/report" className={({ isActive }) => 'nav-link' + (isActive ? ' active' : '')}>Reports</NavLink>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Link to="/assessment" className="btn btn-primary btn-sm nav-cta">Start Assessment</Link>
          <ThemeToggle />
        </div>
      </div>
    </nav>
  );
}

function Footer() {
  return (
    <footer className="footer no-print">
      <div className="container">
        <div className="footer-content">
          <div className="footer-brand">
            <span className="brand-name">NeuroInsight</span>
            <p>AI-Powered ASD Assessment System</p>
          </div>
          <div className="footer-links">
            <Link to="/">Home</Link>
            <Link to="/assessment">Assessment</Link>
            <Link to="/report">Reports</Link>
            <a href="/health">API Status</a>
          </div>
        </div>
        <div className="footer-bottom">
          <p>&copy; 2026 NeuroInsight Research Platform. For research and clinical support use only.</p>
        </div>
      </div>
    </footer>
  );
}

// =============================================================================
// 5. Home page
// =============================================================================
function Home() {
  return (
    <>
      <Navbar />
      <section className="hero">
        <div className="hero-content">
          <span className="badge badge-blue">Research-Grade AI Tool</span>
          <h1 className="hero-title">
            AI-Powered <span className="text-accent">Autism Spectrum Disorder</span><br />
            Assessment System
          </h1>
          <p className="hero-subtitle">
            NeuroInsight leverages advanced machine learning and multi-modal clinical data
            to provide evidence-based ASD risk assessments. Designed for pediatric clinicians,
            researchers, and early intervention specialists.
          </p>
          <div className="hero-actions">
            <Link to="/assessment" className="btn btn-primary btn-lg">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M9 11l3 3L22 4" />
                <path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11" />
              </svg>
              Begin Assessment
            </Link>
            <a href="#how-it-works" className="btn btn-outline btn-lg">Learn More</a>
          </div>
          <div className="hero-stats">
            <div className="stat"><span className="stat-value">87%+</span><span className="stat-label">Model Accuracy</span></div>
            <div className="stat"><span className="stat-value">5</span><span className="stat-label">ML Models</span></div>
            <div className="stat"><span className="stat-value">47</span><span className="stat-label">Clinical Features</span></div>
            <div className="stat"><span className="stat-value">6</span><span className="stat-label">Assessment Steps</span></div>
          </div>
        </div>
        <div className="hero-visual">
          <div className="brain-viz">
            <div className="brain-ring ring-1"></div>
            <div className="brain-ring ring-2"></div>
            <div className="brain-ring ring-3"></div>
            <div className="brain-core">
              <svg width="60" height="60" viewBox="0 0 60 60" fill="none">
                <path d="M15 30 Q22 18 30 30 Q38 42 45 30" stroke="#1a73e8" strokeWidth="3" fill="none" strokeLinecap="round" />
                <circle cx="30" cy="30" r="5" fill="#1a73e8" opacity="0.8" />
                <circle cx="15" cy="30" r="3" fill="#4285f4" opacity="0.6" />
                <circle cx="45" cy="30" r="3" fill="#4285f4" opacity="0.6" />
              </svg>
            </div>
          </div>
        </div>
      </section>

      <section className="section" id="how-it-works">
        <div className="container">
          <div className="section-header">
            <h2 className="section-title">How NeuroInsight Works</h2>
            <p className="section-subtitle">
              A six-step Autism Framework that moves from initial screening through
              developmental and behavioral assessment to a final, AI-supported diagnostic conclusion.
            </p>
          </div>
          <div className="steps-grid">
            {[
              { n: 1, t: 'Initial Screening',      d: 'Collects age, gender, medical history, and family background to decide if deeper evaluation is needed.', b: 'Quick Check' },
              { n: 2, t: 'Diagnostic Interview',   d: 'Structured multiple-choice questions for parents/guardians on behavior, social interaction, and communication.', b: 'MCQ Format' },
              { n: 3, t: 'Developmental Assessment', d: 'Presents images, patterns, and simple tasks to observe understanding, reaction, and decision-making.', b: 'Cognitive Tasks' },
              { n: 4, t: 'Behavioral Analysis',    d: 'Tracks real-time movements, response speed, and interaction patterns (optional camera-based tracking).', b: 'Live Behavior' },
              { n: 5, t: 'Collation & Analysis',   d: 'Merges data from all previous steps and applies machine learning to detect patterns and produce insights.', b: 'ML Pipeline' },
              { n: 6, t: 'Diagnostic Conclusion',  d: 'Generates the final report with risk classification, scores, and clinical recommendations.', b: 'Final Report' },
            ].map((s) => (
              <div key={s.n} className="step-card">
                <div className="step-number">{s.n}</div>
                <h3>{s.t}</h3>
                <p>{s.d}</p>
                <span className="step-badge">{s.b}</span>
              </div>
            ))}
          </div>
          <div className="pipeline-arrow">
            <div className="arrow-line"></div>
            <div className="arrow-label">LightGBM Ensemble → Risk Prediction + SHAP Explanation</div>
          </div>
        </div>
      </section>

      <section className="section section-alt" id="features">
        <div className="container">
          <div className="section-header"><h2 className="section-title">Platform Features</h2></div>
          <div className="features-grid">
            {[
              { c: 'feature-icon-blue',   t: 'Multi-Model Ensemble', d: '5 ML algorithms (LightGBM, Random Forest, SVM, Gradient Boosting, Logistic Regression) with cross-validation.' },
              { c: 'feature-icon-green',  t: 'SHAP Explainability', d: 'Every prediction comes with a feature-level explanation showing which factors contributed most.' },
              { c: 'feature-icon-purple', t: 'Clinical Reports', d: 'Generates structured diagnostic reports with recommendations, risk visualizations, and module breakdown.' },
              { c: 'feature-icon-orange', t: 'REST API', d: 'Full Flask REST API with endpoints for each assessment module, batch prediction, and report generation.' },
            ].map((f) => (
              <div key={f.t} className="feature-card">
                <div className={'feature-icon ' + f.c}>
                  <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <circle cx="12" cy="12" r="9" />
                  </svg>
                </div>
                <h3>{f.t}</h3>
                <p>{f.d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section" id="about">
        <div className="container container-narrow">
          <div className="section-header"><h2 className="section-title">About NeuroInsight</h2></div>
          <div className="about-content">
            <p>
              NeuroInsight is a research-grade AI system designed to assist clinicians in the early
              identification of Autism Spectrum Disorder in children aged 2–12. It integrates
              caretaker-reported data, cognitive testing results, and behavioral observations into
              a single, interpretable risk score.
            </p>
            <p>
              The system uses a <strong>LightGBM ensemble</strong> trained on a synthetic but
              clinically realistic dataset, validated across 5-fold cross-validation. SHAP values
              provide feature-level transparency for every prediction.
            </p>
            <div className="disclaimer-box">
              <strong>Clinical Disclaimer:</strong> NeuroInsight is an AI decision-support tool.
              It is NOT a substitute for formal clinical diagnosis by a qualified healthcare professional.
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </>
  );
}

// =============================================================================
// 6. Assessment page — 6-step Autism Framework
// =============================================================================
//
// Step 1 — Initial Screening         (age, gender, medical history, family bg)
// Step 2 — Diagnostic Interview      (MCQs: behavior / social / communication)
// Step 3 — Developmental Assessment  (images / patterns / decision tasks)
// Step 4 — Behavioral Analysis       (movements, response speed, interaction)
// Step 5 — Collation & Analysis      (ML processing screen)
// Step 6 — Diagnostic Conclusion     (final report + recommendations)
//
// Diagnostic Interview items, grouped into 3 MCQ categories matching the
// Autism Framework: Behavior, Social Interaction, Communication.
const INTERVIEW_ITEMS = [
  // -- Social Interaction
  { key: 'social_interaction_score',      cat: 'social',        label: 'Social Interaction',       desc: 'Eye contact, sharing interest, turn-taking in play' },
  { key: 'peer_relationship_score',       cat: 'social',        label: 'Peer Relationships',       desc: 'Friendship quality, interest in same-age peers' },
  { key: 'play_skills_score',             cat: 'social',        label: 'Play Skills',              desc: 'Imaginative, symbolic, and cooperative play' },
  { key: 'emotional_regulation_score',    cat: 'social',        label: 'Emotional Regulation',     desc: 'Tantrums, meltdowns, frustration tolerance' },
  { key: 'adaptive_behavior_score',       cat: 'social',        label: 'Adaptive Behavior',        desc: 'Flexibility, coping with transitions and changes' },

  // -- Communication
  { key: 'communication_verbal_score',    cat: 'communication', label: 'Verbal Communication',     desc: 'Speech development, vocabulary, sentence use' },
  { key: 'communication_nonverbal_score', cat: 'communication', label: 'Non-Verbal Communication', desc: 'Gestures, pointing, head nodding, facial expression' },
  { key: 'language_delay_score',          cat: 'communication', label: 'Language Delay',           desc: 'Delayed speech milestones, regression, echolalia' },

  // -- Behavior
  { key: 'repetitive_behavior_score',     cat: 'behavior',      label: 'Repetitive Behaviors',     desc: 'Stereotyped movements, restricted interests, scripts' },
  { key: 'sensory_sensitivity_score',     cat: 'behavior',      label: 'Sensory Sensitivity',      desc: 'Over/under-sensitivity to sound, light, touch, taste' },
  { key: 'routine_rigidity_score',        cat: 'behavior',      label: 'Routine Rigidity',         desc: 'Insistence on sameness, distress at unexpected changes' },
  { key: 'attention_focus_score',         cat: 'behavior',      label: 'Attention & Focus',        desc: 'Sustained attention span, selective attention' },
  { key: 'motor_skills_score',            cat: 'behavior',      label: 'Motor Skills',             desc: 'Gross/fine motor coordination, gait, manipulation' },
  { key: 'self_care_score',               cat: 'behavior',      label: 'Self-Care Skills',         desc: 'Independence in dressing, feeding, hygiene' },
  { key: 'anxiety_level_score',           cat: 'behavior',      label: 'Anxiety Level',            desc: 'Anxiety behaviors, phobias, excessive worrying' },
];

const INTERVIEW_OPTIONS = [
  { value: '0', label: 'No concern',              hint: 'Typical for age' },
  { value: '1', label: 'Mild concern',            hint: 'Occasional difficulty' },
  { value: '2', label: 'Moderate concern',        hint: 'Frequent difficulty' },
  { value: '3', label: 'Significant concern',     hint: 'Daily impact' },
  { value: '4', label: 'Severe concern',          hint: 'Marked impairment' },
];
const INTERVIEW_CATEGORIES = [
  { id: 'behavior',      title: 'Behavior Changes',     desc: 'Repetitive behaviors, sensory responses, routines, attention, motor and self-care patterns.' },
  { id: 'social',        title: 'Social Interaction',   desc: 'Engagement with others, peer relationships, play, emotional regulation.' },
  { id: 'communication', title: 'Communication Skills', desc: 'Verbal speech, non-verbal cues, language milestones.' },
];

const DEV_REQUIRED  = ['iq_score', 'processing_speed_ms', 'attention_task_accuracy', 'working_memory_score', 'executive_function_score', 'mood_state'];
const DEV_OPTIONAL  = ['pattern_recognition_accuracy', 'imitation_task_score', 'joint_attention_score', 'theory_of_mind_score'];
const BEH_NUMERIC   = ['gaze_duration_social_ms', 'gaze_aversion_count', 'eye_contact_percentage', 'joint_attention_episodes', 'pointing_response_accuracy', 'imitation_response_rate', 'facial_expression_recognition', 'social_smile_frequency', 'self_stimulatory_behavior_count'];
const BEH_BINARY    = ['hand_flapping_detected', 'body_rocking_detected', 'unusual_posture_detected'];

function buildInitialState() {
  const s = {
    // Step 1 — Initial Screening
    age: '', gender: '',
    family_history_asd: '', premature_birth: '', birth_complications: '', developmental_delay_history: '',
    medical_history_notes: '',           // free-text — sent in patient_info, not features
    // Step 3 — Developmental Assessment
    iq_score: '', processing_speed_ms: '', attention_task_accuracy: '', working_memory_score: '',
    executive_function_score: '', pattern_recognition_accuracy: '', imitation_task_score: '',
    joint_attention_score: '', theory_of_mind_score: '', mood_state: '',
    // Step 4 — Behavioral Analysis
    gaze_duration_social_ms: '', gaze_aversion_count: '', eye_contact_percentage: '',
    joint_attention_episodes: '', pointing_response_accuracy: '', imitation_response_rate: '',
    facial_expression_recognition: '', social_smile_frequency: '', self_stimulatory_behavior_count: '',
    hand_flapping_detected: '0', body_rocking_detected: '0', unusual_posture_detected: '0',
  };
  // Step 2 — Diagnostic Interview defaults (0 = no concern)
  INTERVIEW_ITEMS.forEach((i) => { s[i.key] = '0'; });
  return s;
}

function parseNumeric(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    if (v === '' || v === null || v === undefined) continue;
    const n = Number(v);
    out[k] = isNaN(n) ? v : n;
  }
  return out;
}

function Assessment() {
  const navigate = useNavigate();
  const toast = useToast();
  const [step, setStep] = useState(1);
  const [data, setData] = useState(buildInitialState);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [prediction, setPrediction] = useState(null);
  // PDF analysis state — { filename, findings } once a record has been analyzed.
  const [pdfRecord, setPdfRecord] = useState(null);
  const TOTAL = 6;
  const NEXT_LABELS = [
    '',
    'Next: Diagnostic Interview →',
    'Next: Developmental Assessment →',
    'Next: Behavioral Analysis →',
    'Run Collation & Analysis →',
    '',  // step 5 auto-advances
    '',  // step 6 is final
  ];

  const setField = (k, v) => setData((d) => ({ ...d, [k]: v }));

  const validateStep = (n) => {
    const e = {};
    if (n === 1) {
      const age = parseFloat(data.age);
      if (!data.age || isNaN(age) || age < 2 || age > 12) e.age = 'Age must be between 2.0 and 12.0 years.';
      if (!data.gender) e.gender = 'Please select a gender.';
      ['family_history_asd', 'premature_birth', 'birth_complications', 'developmental_delay_history']
        .forEach((k) => { if (data[k] === '') e[k] = 'Please select an option.'; });
    }
    if (n === 3) DEV_REQUIRED.forEach((k) => { if (data[k] === '') e[k] = 'Required.'; });
    if (n === 4) { if (data.eye_contact_percentage === '') e.eye_contact_percentage = 'Required.'; }
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const goNext = () => {
    if (!validateStep(step)) {
      toast.show('Please fill in all required fields before continuing.', 'error');
      return;
    }
    // Step 4 → 5 triggers ML; step 5 auto-runs predict() then advances to 6.
    setStep((s) => Math.min(TOTAL, s + 1));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };
  const goPrev = () => {
    // Cannot go back from step 5 (processing) or once prediction is done at step 6
    // unless user chooses to start a new assessment. Allow back-navigation up to step 4.
    setStep((s) => Math.max(1, s - 1));
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const runCollation = async () => {
    setSubmitting(true);
    try {
      // Strip UI-only fields before sending to model
      const { medical_history_notes, ...modelInput } = data;
      const features = parseNumeric(modelInput);
      // Merge any features extracted from the uploaded patient-record PDF.
      const pdfMl = (pdfRecord && pdfRecord.findings && pdfRecord.findings.ml_features) || {};
      Object.assign(features, pdfMl);
      const res = await API.post('/api/assessment/predict', features);
      if (!res.ok || !res.data.success) {
        toast.show(res.data?.error || 'Prediction failed.', 'error');
        setStep(4);                       // bounce back so user can fix inputs
        return;
      }
      setPrediction(res.data.prediction);
      // Auto-advance to Diagnostic Conclusion after a short ML-processing animation
      setTimeout(() => {
        setStep(6);
        window.scrollTo({ top: 0, behavior: 'smooth' });
        toast.show('Diagnostic conclusion ready!', 'success');
      }, 2200);
    } catch (err) {
      toast.show('Network error. Is the server running?', 'error');
      setStep(4);
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  // Trigger ML when entering step 5
  useEffect(() => {
    if (step === 5 && !prediction && !submitting) {
      runCollation();
    }
  }, [step]);

  const reset = () => {
    setData(buildInitialState());
    setErrors({});
    setPrediction(null);
    setPdfRecord(null);
    setStep(1);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const generateReport = async () => {
    if (!prediction) return;
    try {
      const { medical_history_notes, ...modelInput } = data;
      const features = parseNumeric(modelInput);
      const pdfMl = (pdfRecord && pdfRecord.findings && pdfRecord.findings.ml_features) || {};
      Object.assign(features, pdfMl);
      const body = {
        patient_data: features,
        patient_info: {
          assessment_date: new Date().toISOString().split('T')[0],
          medical_history: data.medical_history_notes || '',
        },
        predictions: prediction,
        shap_values: prediction.shap_explanation || {},
        pdf_record: pdfRecord || null,
      };
      const res = await API.post('/api/report/generate', body);
      if (!res.ok || !res.data.success) {
        toast.show('Report generation failed.', 'error');
        return;
      }
      sessionStorage.setItem('neuroinsight_report', JSON.stringify(res.data.report));
      toast.show(`Report ${res.data.report_id} generated`, 'success');
      setTimeout(() => navigate(`/report?report=${res.data.report_id}`), 600);
    } catch (err) {
      toast.show('Failed to generate report.', 'error');
      console.error(err);
    }
  };

  // Hide previous/next buttons on automatic (5) and terminal (6) steps
  const showPrev = step > 1 && step !== 5 && step !== 6;
  const showNext = step >= 1 && step <= 4;

  return (
    <>
      <Navbar />
      <main className="assessment-main">
        <div className="assessment-container">
          <div className="assessment-header">
            <h1>ASD Risk Assessment — Autism Framework</h1>
            <p>Six structured steps from initial screening to a final diagnostic conclusion.</p>
          </div>

          <ProgressBar step={step} total={TOTAL} />

          {step === 1 && (
            <StepInitial data={data} setField={setField} errors={errors}
              pdfRecord={pdfRecord} setPdfRecord={setPdfRecord} />
          )}
          {step === 2 && <StepDiagnosticInterview data={data} setField={setField} />}
          {step === 3 && <StepDevelopmental data={data} setField={setField} errors={errors} />}
          {step === 4 && <StepBehavioralAnalysis data={data} setField={setField} errors={errors} />}
          {step === 5 && <StepCollation submitting={submitting} hasPrediction={!!prediction} />}
          {step === 6 && prediction && (
            <StepDiagnosticConclusion
              prediction={prediction}
              onReset={reset}
              onGenerateReport={generateReport}
            />
          )}

          <div className="form-nav">
            {showPrev && <button type="button" className="btn btn-outline" onClick={goPrev}>← Previous</button>}
            {showNext && (
              <button type="button" className="btn btn-primary" onClick={goNext}>
                {NEXT_LABELS[step]}
              </button>
            )}
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}

function ProgressBar({ step, total }) {
  const labels = [
    'Initial Screening',
    'Diagnostic Interview',
    'Developmental Assessment',
    'Behavioral Analysis',
    'Collation & Analysis',
    'Diagnostic Conclusion',
  ];
  return (
    <div className="progress-container">
      <div className="progress-bar-outer">
        <div className="progress-bar-inner" style={{ width: `${(step / total) * 100}%` }} />
      </div>
      <div className="progress-steps">
        {labels.map((l, i) => {
          const n = i + 1;
          const cls = n === step ? 'active' : n < step ? 'completed' : '';
          return (
            <div key={n} className={'progress-step ' + cls}>
              <div className="step-dot">{n}</div>
              <span>{l}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function FieldError({ msg }) { return msg ? <span className="field-error">{msg}</span> : null; }

function RadioYesNo({ name, value, onChange }) {
  return (
    <div className="radio-group">
      <label className="radio-label"><input type="radio" name={name} checked={value === '1'} onChange={() => onChange('1')} /> Yes</label>
      <label className="radio-label"><input type="radio" name={name} checked={value === '0'} onChange={() => onChange('0')} /> No</label>
    </div>
  );
}

// ---------------------------------------------------------------------------
// PDF patient-record uploader (used inside Step 1 — Initial Screening)
// Submits a PDF to /api/assessment/analyze-pdf and shows extracted findings.
// User can one-click apply suggested feature flags to the form.
// ---------------------------------------------------------------------------
function PdfRecordUploader({ pdfRecord, setPdfRecord, applySuggestions }) {
  const toast = useToast();
  const [uploading, setUploading] = useState(false);
  const [error, setError]         = useState('');
  const fileRef                   = useRef(null);

  const onChange = async (e) => {
    setError('');
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files are accepted.');
      return;
    }
    if (file.size > 8 * 1024 * 1024) {
      setError('File too large. Limit is 8 MB.');
      return;
    }
    setUploading(true);
    try {
      const res = await API.upload('/api/assessment/analyze-pdf', file);
      if (!res.ok || !res.data.success) {
        const msg = res.data?.error || 'PDF analysis failed.';
        setError(msg);
        toast.show(msg, 'error');
        return;
      }
      const record = { filename: res.data.filename, findings: res.data.findings };
      setPdfRecord(record);
      const nMatches = (record.findings.matches || []).length;
      if (nMatches > 0) {
        toast.show(`PDF analyzed — ${nMatches} relevant finding${nMatches === 1 ? '' : 's'} detected.`, 'success');
      } else {
        toast.show('PDF analyzed — no ASD-relevant findings detected.', 'info');
      }
    } catch (err) {
      console.error(err);
      const msg = 'Network error analyzing PDF. Is the server running?';
      setError(msg);
      toast.show(msg, 'error');
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const onClear = () => {
    setPdfRecord(null);
    setError('');
    if (fileRef.current) fileRef.current.value = '';
  };

  const findings = pdfRecord && pdfRecord.findings;
  const suggestedFlags = (findings && findings.suggested_flags) || {};
  const suggestedKeys  = Object.keys(suggestedFlags);

  return (
    <div className="pdf-uploader">
      <div className="pdf-uploader-header">
        <h3 className="form-subheader" style={{ margin: 0, border: 0 }}>Patient Records (PDF)</h3>
        <p className="pdf-uploader-desc">
          Upload a patient record, prior assessment, or treatment-history PDF.
          The system extracts text and runs a clinical-keyword analysis to surface
          ASD-relevant indicators that feed into the ML pipeline.
        </p>
      </div>

      {!pdfRecord && (
        <div className="pdf-drop">
          <input
            ref={fileRef}
            type="file"
            accept="application/pdf,.pdf"
            id="pdf-record-input"
            style={{ display: 'none' }}
            onChange={onChange}
          />
          <label htmlFor="pdf-record-input" className={'btn btn-outline' + (uploading ? ' btn-disabled' : '')}>
            {uploading ? 'Analyzing…' : 'Choose PDF File'}
          </label>
          <span className="pdf-drop-hint">Max 8 MB · text-based PDFs only (scanned images not supported).</span>
          {error && <div className="pdf-error">{error}</div>}
        </div>
      )}

      {pdfRecord && findings && (
        <div className="pdf-findings">
          <div className="pdf-findings-head">
            <div>
              <strong>{pdfRecord.filename}</strong>
              <span className="pdf-findings-meta">
                {' · '}{findings.text_length || 0} chars extracted
                {' · '}evidence score {(findings.evidence_score || 0).toFixed(2)}
              </span>
            </div>
            <button className="btn btn-sm btn-outline" onClick={onClear}>Remove</button>
          </div>

          <div className="pdf-summary">{findings.summary}</div>

          {suggestedKeys.length > 0 && (
            <div className="pdf-suggestions">
              <div className="pdf-suggestions-title">Suggested form values from PDF:</div>
              <ul>
                {suggestedKeys.map((k) => (
                  <li key={k}>
                    <code>{k.replace(/_/g, ' ')}</code> →{' '}
                    <strong>{suggestedFlags[k] === '1' ? 'Yes' : 'No'}</strong>
                  </li>
                ))}
              </ul>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                onClick={() => {
                  applySuggestions(suggestedFlags);
                  toast.show('Suggested values applied to the form.', 'success');
                }}
              >
                Apply suggestions to form
              </button>
            </div>
          )}

          {(findings.matches || []).length > 0 && (
            <details className="pdf-matches">
              <summary>{findings.matches.length} detected phrases</summary>
              <ul className="pdf-matches-list">
                {findings.matches.slice(0, 25).map((m, i) => (
                  <li key={i}>
                    <span className="pdf-match-cat">{m.category}</span>
                    <span className="pdf-match-phrase">"{m.phrase}"</span>
                    <span className="pdf-match-snippet">{m.snippet}</span>
                  </li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </div>
  );
}

function StepInitial({ data, setField, errors, pdfRecord, setPdfRecord }) {
  return (
    <div className="form-step active">
      <div className="step-header">
        <span className="module-badge">Step 1</span>
        <h2>Initial Screening</h2>
        <p>
          Quick check to collect general details and decide whether deeper evaluation is needed.
          Captures age, gender, medical history, and family background.
        </p>
      </div>

      <PdfRecordUploader
        pdfRecord={pdfRecord}
        setPdfRecord={setPdfRecord}
        applySuggestions={(flags) => {
          Object.entries(flags || {}).forEach(([k, v]) => setField(k, v));
        }}
      />


      <h3 className="form-subheader">Demographics</h3>
      <div className="form-grid">
        <div className="form-group">
          <label>Child's Age (years) <span className="required">*</span></label>
          <input type="number" min="2" max="12" step="0.1" placeholder="e.g. 4.5"
            className={'form-control' + (errors.age ? ' error' : '')}
            value={data.age} onChange={(e) => setField('age', e.target.value)} />
          <span className="field-hint">Range: 2.0 – 12.0 years</span>
          <FieldError msg={errors.age} />
        </div>
        <div className="form-group">
          <label>Gender <span className="required">*</span></label>
          <select className={'form-control' + (errors.gender ? ' error' : '')}
            value={data.gender} onChange={(e) => setField('gender', e.target.value)}>
            <option value="">Select gender</option>
            <option value="0">Male</option>
            <option value="1">Female</option>
          </select>
          <FieldError msg={errors.gender} />
        </div>
      </div>

      <h3 className="form-subheader">Medical History</h3>
      <div className="form-grid">
        {[
          ['premature_birth',             'Premature Birth (<37 weeks)'],
          ['birth_complications',         'Birth Complications'],
          ['developmental_delay_history', 'Developmental Delay History'],
        ].map(([key, label]) => (
          <div key={key} className="form-group">
            <label>{label} <span className="required">*</span></label>
            <RadioYesNo name={key} value={data[key]} onChange={(v) => setField(key, v)} />
            <FieldError msg={errors[key]} />
          </div>
        ))}
        <div className="form-group form-group-wide">
          <label>Other Medical History / Notes</label>
          <textarea className="form-control" rows="3"
            placeholder="e.g. ongoing conditions, hospitalisations, allergies, medications…"
            value={data.medical_history_notes}
            onChange={(e) => setField('medical_history_notes', e.target.value)} />
          <span className="field-hint">Optional — included in the final report.</span>
        </div>
      </div>

      <h3 className="form-subheader">Family Background</h3>
      <div className="form-grid">
        <div className="form-group">
          <label>Family History of ASD <span className="required">*</span></label>
          <RadioYesNo name="family_history_asd" value={data.family_history_asd}
            onChange={(v) => setField('family_history_asd', v)} />
          <span className="field-hint">First- or second-degree relative with confirmed ASD.</span>
          <FieldError msg={errors.family_history_asd} />
        </div>
      </div>
    </div>
  );
}

function StepDiagnosticInterview({ data, setField }) {
  // Number each question continuously across categories so parents
  // see "Q5 of 15" style progression even when grouped.
  let qNum = 0;

  return (
    <div className="form-step active">
      <div className="step-header">
        <span className="module-badge">Step 2</span>
        <h2>Diagnostic Interview</h2>
        <p>
          Structured multiple-choice questions for parents and guardians, focused on
          <strong> behavior changes</strong>, <strong>social interaction</strong>, and
          <strong> communication skills</strong>. Pick the option that best matches your
          observations of the child over the past few months.
        </p>
      </div>

      {INTERVIEW_CATEGORIES.map((cat) => {
        const items = INTERVIEW_ITEMS.filter((i) => i.cat === cat.id);
        return (
          <div key={cat.id} className="interview-category">
            <div className="interview-category-header">
              <h3>{cat.title}</h3>
              <p>{cat.desc}</p>
            </div>
            <div className="mcq-grid">
              {items.map((item) => {
                qNum += 1;
                return (
                  <div key={item.key} className="mcq-row">
                    <div className="mcq-question">
                      <span className="mcq-num">Q{qNum}</span>
                      <div>
                        <div className="mcq-label">{item.label}</div>
                        <div className="mcq-desc">{item.desc}</div>
                      </div>
                    </div>
                    <div className="mcq-options">
                      {INTERVIEW_OPTIONS.map((opt) => {
                        const checked = String(data[item.key]) === opt.value;
                        return (
                          <label key={opt.value}
                            className={'mcq-option' + (checked ? ' selected' : '')}>
                            <input type="radio" name={item.key} value={opt.value}
                              checked={checked}
                              onChange={() => setField(item.key, opt.value)} />
                            <span className="mcq-option-label">{opt.label}</span>
                            <span className="mcq-option-hint">{opt.hint}</span>
                          </label>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function NumberInput({ id, label, hint, required, value, onChange, error, ...rest }) {
  return (
    <div className="form-group">
      <label>{label}{required && <> <span className="required">*</span></>}</label>
      <input type="number" className={'form-control' + (error ? ' error' : '')}
        value={value} onChange={(e) => onChange(e.target.value)} {...rest} />
      {hint && <span className="field-hint">{hint}</span>}
      <FieldError msg={error} />
    </div>
  );
}

function StepDevelopmental({ data, setField, errors }) {
  // The Autism Framework asks the system to show images, patterns, and simple
  // tasks while observing understanding, reaction, and decision-making.
  // We expose those tasks as named cards and capture the resulting scores.
  const understandingFields = [
    { k: 'iq_score',                     l: 'Image Recognition (IQ-equivalent)', min: 40,  max: 130, step: 1,    ph: 'e.g. 85',  hint: 'Range: 40 – 130', req: true },
    { k: 'pattern_recognition_accuracy', l: 'Pattern Matching Accuracy',         min: 0,   max: 1,   step: 0.01, ph: 'e.g. 0.72', hint: '0.0 – 1.0' },
    { k: 'working_memory_score',         l: 'Working Memory (Sequence Recall)',  min: 0,   max: 100, step: 1,    ph: 'e.g. 65',  hint: 'Range: 0 – 100', req: true },
  ];
  const reactionFields = [
    { k: 'processing_speed_ms',     l: 'Reaction Time (ms)',          min: 200, max: 1500, step: 1,    ph: 'e.g. 450',  hint: 'Time to respond to a stimulus', req: true },
    { k: 'attention_task_accuracy', l: 'Attention Task Accuracy',     min: 0,   max: 1,    step: 0.01, ph: 'e.g. 0.75', hint: '0.0 – 1.0', req: true },
    { k: 'imitation_task_score',    l: 'Imitation Task Score',        min: 0,   max: 100,  step: 1,    ph: 'e.g. 55',   hint: 'Mimicry of demonstrated actions' },
  ];
  const decisionFields = [
    { k: 'executive_function_score', l: 'Executive Function (Decision Tasks)', min: 0, max: 100, step: 1, ph: 'e.g. 60', hint: 'Plan, switch, inhibit', req: true },
    { k: 'joint_attention_score',    l: 'Joint Attention Score',                min: 0, max: 100, step: 1, ph: 'e.g. 50', hint: 'Sharing focus with examiner' },
    { k: 'theory_of_mind_score',     l: 'Theory of Mind Score',                 min: 0, max: 100, step: 1, ph: 'e.g. 48', hint: 'Inferring intent of others' },
  ];

  const taskCards = [
    {
      icon: '🧩',
      title: 'Pattern & Image Tasks',
      desc:  'Visual sequences, shape matching, and image-recognition trials.',
      measures: 'Understanding',
    },
    {
      icon: '⏱️',
      title: 'Stimulus Response Tasks',
      desc:  'Timed prompts that record how quickly and accurately the child responds.',
      measures: 'Reaction',
    },
    {
      icon: '🎯',
      title: 'Decision-Making Tasks',
      desc:  'Sorting, matching, and rule-switching tasks.',
      measures: 'Decision-Making',
    },
  ];

  return (
    <div className="form-step active">
      <div className="step-header">
        <span className="module-badge">Step 3</span>
        <h2>Developmental Assessment</h2>
        <p>
          The system shows the child a series of images, patterns, and simple tasks,
          then records measures of <strong>understanding</strong>,
          <strong> reaction</strong>, and <strong>decision-making</strong> to gauge cognitive
          and developmental ability.
        </p>
      </div>

      <div className="task-card-grid">
        {taskCards.map((c) => (
          <div key={c.title} className="task-card">
            <div className="task-card-icon" aria-hidden="true">{c.icon}</div>
            <div className="task-card-body">
              <h4>{c.title}</h4>
              <p>{c.desc}</p>
              <span className="task-card-tag">Measures: {c.measures}</span>
            </div>
          </div>
        ))}
      </div>

      <h3 className="form-subheader">Understanding (Images / Patterns)</h3>
      <div className="form-grid">
        {understandingFields.map((f) => (
          <NumberInput key={f.k} label={f.l} hint={f.hint} required={f.req}
            min={f.min} max={f.max} step={f.step} placeholder={f.ph}
            value={data[f.k]} onChange={(v) => setField(f.k, v)} error={errors[f.k]} />
        ))}
      </div>

      <h3 className="form-subheader">Reaction (Stimulus Response)</h3>
      <div className="form-grid">
        {reactionFields.map((f) => (
          <NumberInput key={f.k} label={f.l} hint={f.hint} required={f.req}
            min={f.min} max={f.max} step={f.step} placeholder={f.ph}
            value={data[f.k]} onChange={(v) => setField(f.k, v)} error={errors[f.k]} />
        ))}
      </div>

      <h3 className="form-subheader">Decision-Making</h3>
      <div className="form-grid">
        {decisionFields.map((f) => (
          <NumberInput key={f.k} label={f.l} hint={f.hint} required={f.req}
            min={f.min} max={f.max} step={f.step} placeholder={f.ph}
            value={data[f.k]} onChange={(v) => setField(f.k, v)} error={errors[f.k]} />
        ))}
        <div className="form-group">
          <label>Mood During Assessment <span className="required">*</span></label>
          <select className={'form-control' + (errors.mood_state ? ' error' : '')}
            value={data.mood_state} onChange={(e) => setField('mood_state', e.target.value)}>
            <option value="">Select mood</option>
            <option value="0">Calm</option>
            <option value="1">Neutral</option>
            <option value="2">Agitated</option>
          </select>
          <FieldError msg={errors.mood_state} />
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Behavioral video session — task script & feature aggregation
//
// Tasks are adapted from validated paediatric ASD screening / observation
// instruments:
//   • M-CHAT-R/F (Modified Checklist for Autism in Toddlers, Revised w/ Follow-Up)
//   • ADOS-2 Toddler Module (press / response paradigms)
//   • ESCS (Early Social Communication Scales) — joint attention coding
//   • RBQ-2 (Repetitive Behaviour Questionnaire) — RRB items
//
// While the webcam records video for clinical review, the caretaker (who is in
// the room with the child following the on-screen instructions) taps event
// buttons. Those tap events are aggregated into the existing behavioural
// feature fields automatically — no manual data entry required.
// ---------------------------------------------------------------------------
const VIDEO_TASKS = [
  {
    id: 'name_response',
    title: 'Task 1 — Name Response',
    duration: 15,
    instruction: 'Stand slightly behind or to the side of the child. Call the child by their name 3 times, pausing 4–5 seconds between calls. Tap "Name called" each time you call, and "Child responded" if they look or turn toward you.',
    reference: 'M-CHAT-R/F item 13 · ADOS-2 Toddler Module RSI',
    interactions: [
      { id: 'name_call',     type: 'count',  label: 'Name called',                 icon: '📣' },
      { id: 'name_response', type: 'binary', label: 'Child responded (turn/look)', icon: '👀' },
    ],
  },
  {
    id: 'eye_contact',
    title: 'Task 2 — Eye Contact Observation',
    duration: 30,
    instruction: 'Sit at the child\'s eye level and engage them in conversation or play. Tap "Eye contact" each time they look at your face, and "Looked away" each time they avert their gaze.',
    reference: 'ADOS-2 Module 1 — quality of social overtures (BR1–BR3)',
    interactions: [
      { id: 'eye_contact_tap',   type: 'count', label: 'Eye contact made', icon: '👁️' },
      { id: 'gaze_aversion_tap', type: 'count', label: 'Looked away',      icon: '↩️' },
    ],
  },
  {
    id: 'joint_attention',
    title: 'Task 3 — Joint Attention (Pointing)',
    duration: 15,
    instruction: 'Point at an interesting object across the room and say "Look!" with excitement. Tap whether the child followed your point with their eyes / head.',
    reference: 'ESCS — Responding to Joint Attention (RJA)',
    interactions: [
      { id: 'point_response', type: 'binary', label: 'Followed pointing', icon: '👉' },
    ],
  },
  {
    id: 'social_smile',
    title: 'Task 4 — Reciprocal Social Smile',
    duration: 20,
    instruction: 'Smile warmly and make playful faces at the child. Tap "Smiled back" each time the child returns a smile.',
    reference: 'M-CHAT-R/F item 9 — reciprocal social smiling',
    interactions: [
      { id: 'smile_back', type: 'count', label: 'Smiled back', icon: '😊' },
    ],
  },
  {
    id: 'imitation',
    title: 'Task 5 — Motor Imitation',
    duration: 25,
    instruction: 'Demonstrate three simple actions in turn: clap your hands, wave goodbye, and touch your nose. Tap "Imitated" each time the child copies your action.',
    reference: 'ADOS-2 Toddler Module — Functional and Symbolic Imitation',
    interactions: [
      { id: 'imitation_yes', type: 'count', label: 'Imitated',         icon: '🪞' },
      { id: 'imitation_no',  type: 'count', label: 'Did not imitate',  icon: '⏸' },
    ],
  },
  {
    id: 'sharing',
    title: 'Task 6 — Showing & Sharing Interest',
    duration: 15,
    instruction: 'Hand the child an interesting small toy. Do they bring it back to show you, share excitement, or look up at you while playing?',
    reference: 'ESCS — Initiating Joint Attention (IJA)',
    interactions: [
      { id: 'sharing_yes', type: 'binary', label: 'Showed/shared with you', icon: '🤝' },
    ],
  },
  {
    id: 'facial_expression',
    title: 'Task 7 — Facial Expression Recognition',
    duration: 15,
    instruction: 'Make a sad or surprised face (briefly). Does the child notice and respond — concerned look, comfort, or mirror the expression?',
    reference: 'ADOS-2 Module 1 — affect recognition probe',
    interactions: [
      { id: 'fe_yes', type: 'binary', label: 'Recognized & responded', icon: '🫥' },
    ],
  },
  {
    id: 'repetitive_obs',
    title: 'Task 8 — Free Observation: Repetitive Behaviors',
    duration: 30,
    instruction: 'Let the child play freely with the toys. Tap each behavior every time you observe it (multiple taps welcome). Leave taps at zero if no such behavior is seen.',
    reference: 'RBQ-2 · ADOS-2 RRB items (Stereotyped Mannerisms, Unusual Sensory Interest)',
    interactions: [
      { id: 'hand_flap',       type: 'count', label: 'Hand flapping',     icon: '👏' },
      { id: 'body_rock',       type: 'count', label: 'Body rocking',      icon: '🔄' },
      { id: 'unusual_posture', type: 'count', label: 'Unusual posture',   icon: '🧍' },
      { id: 'stimming_other',  type: 'count', label: 'Other stimming',    icon: '🌀' },
    ],
  },
];

// Build a flat zero-initialised event tally across all tasks.
function buildEmptyEvents() {
  const e = {};
  VIDEO_TASKS.forEach((t) => t.interactions.forEach((i) => { e[i.id] = 0; }));
  return e;
}

// Aggregate raw tap events into the 12 behavioral feature fields.
function computeFeaturesFromSession(events) {
  const eyeContactDur = VIDEO_TASKS.find((t) => t.id === 'eye_contact').duration;
  const smileDur      = VIDEO_TASKS.find((t) => t.id === 'social_smile').duration;
  const eyeContactTaps    = events.eye_contact_tap   || 0;
  const gazeAversionTaps  = events.gaze_aversion_tap || 0;
  const eyeContactPct = Math.min(1,
    eyeContactTaps / Math.max(1, eyeContactTaps + gazeAversionTaps)
  );
  const gazeDurMs = eyeContactTaps > 0
    ? Math.min(5000, Math.round((eyeContactDur * 1000) / eyeContactTaps))
    : 800;
  const imYes = events.imitation_yes || 0;
  const imNo  = events.imitation_no  || 0;
  const imRate = (imYes + imNo) > 0 ? imYes / (imYes + imNo) : 0;
  const smileRate = (events.smile_back || 0) / (smileDur / 60);

  return {
    // Movements
    hand_flapping_detected:    (events.hand_flap       || 0) > 0 ? '1' : '0',
    body_rocking_detected:     (events.body_rock       || 0) > 0 ? '1' : '0',
    unusual_posture_detected:  (events.unusual_posture || 0) > 0 ? '1' : '0',
    self_stimulatory_behavior_count:
      (events.stimming_other || 0) +
      (events.hand_flap      || 0) +
      (events.body_rock      || 0) +
      (events.unusual_posture|| 0),
    // Response Speed
    gaze_duration_social_ms:    gazeDurMs,
    gaze_aversion_count:        gazeAversionTaps,
    imitation_response_rate:    Number(imRate.toFixed(2)),
    pointing_response_accuracy: events.point_response ? 1 : 0,
    // Interaction Patterns
    eye_contact_percentage:     Number(eyeContactPct.toFixed(2)),
    joint_attention_episodes:   (events.point_response ? 1 : 0)
                              + (events.sharing_yes   ? 1 : 0)
                              + Math.min(8, eyeContactTaps),
    facial_expression_recognition: events.fe_yes ? 1 : 0,
    social_smile_frequency:     Number(Math.min(10, smileRate).toFixed(1)),
  };
}

// ---------------------------------------------------------------------------
// VideoBehavioralSession — webcam + task script + tap-event capture
// ---------------------------------------------------------------------------
function VideoBehavioralSession({ onApply, onCancel }) {
  const toast = useToast();
  // Phases: idle → ready (camera live) → running (task in progress) → done
  const [phase,     setPhase]     = useState('idle');
  const [taskIdx,   setTaskIdx]   = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [events,    setEvents]    = useState(buildEmptyEvents);
  const [videoUrl,  setVideoUrl]  = useState(null);
  const [error,     setError]     = useState('');

  const videoRef    = useRef(null);
  const streamRef   = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef   = useRef([]);
  const tickRef     = useRef(null);

  // Cleanup helper
  const stopCamera = () => {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      try { recorderRef.current.stop(); } catch (e) {}
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (tickRef.current) {
      clearInterval(tickRef.current);
      tickRef.current = null;
    }
  };

  useEffect(() => () => stopCamera(), []);   // cleanup on unmount

  // Request camera permission and show live preview
  const requestCamera = async () => {
    setError('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError('Camera access is not supported in this browser.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user', width: 640, height: 480 },
        audio: true,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.muted = true;
        videoRef.current.playsInline = true;
        await videoRef.current.play().catch(() => {});
      }
      setPhase('ready');
    } catch (err) {
      console.error(err);
      setError('Could not access the camera. Please grant permission and try again.');
    }
  };

  // Begin the recording + task sequence
  const startSession = () => {
    if (!streamRef.current) {
      setError('Camera not ready.');
      return;
    }
    chunksRef.current = [];
    let recorder;
    try {
      recorder = new MediaRecorder(streamRef.current, { mimeType: 'video/webm' });
    } catch (e) {
      try {
        recorder = new MediaRecorder(streamRef.current);
      } catch (e2) {
        setError('Video recording is not supported in this browser.');
        return;
      }
    }
    recorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
    };
    recorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: 'video/webm' });
      setVideoUrl(URL.createObjectURL(blob));
    };
    recorder.start();
    recorderRef.current = recorder;

    setPhase('running');
    setTaskIdx(0);
    setSecondsLeft(VIDEO_TASKS[0].duration);
    startTick(0);
  };

  // Per-task countdown
  const startTick = (idx) => {
    if (tickRef.current) clearInterval(tickRef.current);
    tickRef.current = setInterval(() => {
      setSecondsLeft((s) => {
        if (s > 1) return s - 1;
        // Time up — advance to next task
        clearInterval(tickRef.current);
        tickRef.current = null;
        advanceTask(idx);
        return 0;
      });
    }, 1000);
  };

  const advanceTask = (idx) => {
    const next = idx + 1;
    if (next >= VIDEO_TASKS.length) {
      finishSession();
    } else {
      setTaskIdx(next);
      setSecondsLeft(VIDEO_TASKS[next].duration);
      startTick(next);
    }
  };

  const skipTask = () => {
    if (tickRef.current) { clearInterval(tickRef.current); tickRef.current = null; }
    advanceTask(taskIdx);
  };

  const finishSession = () => {
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      try { recorderRef.current.stop(); } catch (e) {}
    }
    // Stop camera tracks but keep the recorded blob URL alive for download.
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setPhase('done');
    toast.show('Behavioral session complete — features computed from tap events.', 'success');
  };

  // Tap handlers
  const tapEvent = (interaction) => {
    if (phase !== 'running') return;
    setEvents((prev) => {
      const cur = prev[interaction.id] || 0;
      // Binary interactions saturate at 1; counts increment freely
      const nextVal = interaction.type === 'binary'
        ? (cur ? 0 : 1)        // toggle so user can correct
        : cur + 1;
      return { ...prev, [interaction.id]: nextVal };
    });
  };

  const applyToForm = () => {
    const features = computeFeaturesFromSession(events);
    onApply(features, videoUrl);
  };

  const restart = () => {
    stopCamera();
    if (videoUrl) { try { URL.revokeObjectURL(videoUrl); } catch (e) {} }
    setVideoUrl(null);
    setEvents(buildEmptyEvents());
    setTaskIdx(0);
    setSecondsLeft(0);
    setPhase('idle');
  };

  const currentTask = VIDEO_TASKS[taskIdx];
  const totalTasks  = VIDEO_TASKS.length;
  const progressPct = phase === 'running'
    ? ((taskIdx + (1 - secondsLeft / currentTask.duration)) / totalTasks) * 100
    : (phase === 'done' ? 100 : 0);

  return (
    <div className="video-session">
      <div className="video-session-head">
        <div>
          <h3>Behavioral Video Session</h3>
          <p>
            The webcam records the child while you, the caretaker, follow {totalTasks} short
            tasks and tap event buttons as you observe behaviors. The system aggregates your
            taps into all behavioral features automatically — no manual entry needed.
          </p>
        </div>
        <button type="button" className="btn btn-sm btn-outline" onClick={onCancel}>
          Cancel & enter manually
        </button>
      </div>

      {error && <div className="pdf-error" style={{ marginBottom: 12 }}>{error}</div>}

      <div className="video-stage">
        <video ref={videoRef} autoPlay muted playsInline className="video-preview" />
        {phase === 'running' && (
          <div className="video-overlay">
            <div className="video-rec-dot" /> REC
          </div>
        )}
        {phase === 'idle' && (
          <div className="video-placeholder">
            <span>📷 Camera off</span>
            <button type="button" className="btn btn-primary" onClick={requestCamera}>
              Enable Camera & Microphone
            </button>
          </div>
        )}
      </div>

      {phase === 'ready' && (
        <div className="video-controls">
          <button type="button" className="btn btn-success btn-lg" onClick={startSession}>
            ▶ Start Recording &amp; Begin Tasks
          </button>
          <p className="video-hint">
            Position the child in view of the camera. Tasks will run automatically with countdowns.
          </p>
        </div>
      )}

      {phase === 'running' && currentTask && (
        <>
          <div className="video-progress">
            <div className="video-progress-bar" style={{ width: `${progressPct}%` }} />
          </div>
          <div className="video-task-card">
            <div className="video-task-head">
              <div>
                <span className="video-task-num">Task {taskIdx + 1} / {totalTasks}</span>
                <h4>{currentTask.title}</h4>
              </div>
              <div className="video-countdown">
                <div className="video-countdown-num">{secondsLeft}</div>
                <div className="video-countdown-lbl">seconds</div>
              </div>
            </div>
            <p className="video-task-instruction">{currentTask.instruction}</p>
            <p className="video-task-ref">Reference: {currentTask.reference}</p>

            <div className="video-task-actions">
              {currentTask.interactions.map((iact) => {
                const v = events[iact.id] || 0;
                const isBinary = iact.type === 'binary';
                const active = isBinary ? v === 1 : v > 0;
                return (
                  <button
                    key={iact.id}
                    type="button"
                    className={'video-tap-btn' + (active ? ' active' : '')}
                    onClick={() => tapEvent(iact)}
                  >
                    <span className="video-tap-icon">{iact.icon}</span>
                    <span className="video-tap-label">{iact.label}</span>
                    <span className="video-tap-count">
                      {isBinary ? (v === 1 ? 'YES' : 'no') : v}
                    </span>
                  </button>
                );
              })}
            </div>
            <div className="video-task-foot">
              <button type="button" className="btn btn-outline btn-sm" onClick={skipTask}>
                Skip task →
              </button>
            </div>
          </div>
        </>
      )}

      {phase === 'done' && (
        <div className="video-summary">
          <h4>Session Complete</h4>
          <p>The system has aggregated your tap events into the following feature values:</p>
          <SessionSummary events={events} />
          {videoUrl && (
            <div className="video-download">
              <a className="btn btn-outline btn-sm" href={videoUrl}
                 download={`neuroinsight-behavioral-${Date.now()}.webm`}>
                ⬇ Download recording (.webm)
              </a>
              <span className="field-hint" style={{ marginLeft: 12 }}>
                Recording is held in your browser only — never uploaded automatically.
              </span>
            </div>
          )}
          <div className="video-summary-actions">
            <button type="button" className="btn btn-outline" onClick={restart}>
              ↻ Run Again
            </button>
            <button type="button" className="btn btn-primary" onClick={applyToForm}>
              Apply to Behavioral Form
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

// Render a compact preview of the auto-computed features.
function SessionSummary({ events }) {
  const features = computeFeaturesFromSession(events);
  const rows = [
    ['Eye contact %',           features.eye_contact_percentage],
    ['Gaze aversion count',     features.gaze_aversion_count],
    ['Social gaze duration ms', features.gaze_duration_social_ms],
    ['Joint attention episodes',features.joint_attention_episodes],
    ['Pointing response',       features.pointing_response_accuracy],
    ['Imitation rate',          features.imitation_response_rate],
    ['Facial expr. recognition',features.facial_expression_recognition],
    ['Social smile / min',      features.social_smile_frequency],
    ['Hand flapping',           features.hand_flapping_detected === '1' ? 'Yes' : 'No'],
    ['Body rocking',            features.body_rocking_detected === '1' ? 'Yes' : 'No'],
    ['Unusual posture',         features.unusual_posture_detected === '1' ? 'Yes' : 'No'],
    ['Stimming count',          features.self_stimulatory_behavior_count],
  ];
  return (
    <table className="info-table">
      <tbody>
        {rows.map(([k, v]) => (
          <tr key={k}><td className="info-key">{k}</td><td>{String(v)}</td></tr>
        ))}
      </tbody>
    </table>
  );
}

function StepBehavioralAnalysis({ data, setField, errors }) {
  // Mode toggle: video session (default, recommended) vs. manual entry.
  const [mode, setMode] = useState('intro');   // intro | video | manual

  const onApplySession = (features /*, videoUrl */) => {
    Object.entries(features).forEach(([k, v]) => setField(k, String(v)));
    setMode('manual');                        // let caretaker verify & adjust
  };

  // The framework groups behavioral analysis into:
  //   • Movements          — stereotyped actions, posture, stimming
  //   • Response Speed     — gaze timing, response rates
  //   • Interaction Patterns — eye contact, joint attention, social smile
  const movementBinary = [
    ['hand_flapping_detected',   'Hand Flapping Observed'],
    ['body_rocking_detected',    'Body Rocking Observed'],
    ['unusual_posture_detected', 'Unusual Posture Observed'],
  ];
  const movementNumeric = [
    { k: 'self_stimulatory_behavior_count', l: 'Self-Stimulatory Behaviors (count)', min: 0, max: 25, step: 1, ph: 'e.g. 5' },
  ];
  const responseFields = [
    { k: 'gaze_duration_social_ms', l: 'Social Gaze Duration (ms)',   min: 200, max: 5000, step: 10,   ph: 'e.g. 1800' },
    { k: 'gaze_aversion_count',     l: 'Gaze Aversion Count',         min: 0,   max: 30,   step: 1,    ph: 'e.g. 7' },
    { k: 'imitation_response_rate', l: 'Imitation Response Rate',     min: 0,   max: 1,    step: 0.01, ph: 'e.g. 0.55', hint: '0.0 – 1.0' },
    { k: 'pointing_response_accuracy', l: 'Pointing Response Accuracy', min: 0, max: 1,    step: 0.01, ph: 'e.g. 0.60', hint: '0.0 – 1.0' },
  ];
  const interactionFields = [
    { k: 'eye_contact_percentage',          l: 'Eye Contact (%)',                   min: 0, max: 1,  step: 0.01, ph: 'e.g. 0.45', hint: '0.0 – 1.0', req: true },
    { k: 'joint_attention_episodes',        l: 'Joint Attention Episodes',          min: 0, max: 25, step: 1,    ph: 'e.g. 6' },
    { k: 'facial_expression_recognition',   l: 'Facial Expression Recognition',     min: 0, max: 1,  step: 0.01, ph: 'e.g. 0.50', hint: '0.0 – 1.0' },
    { k: 'social_smile_frequency',          l: 'Social Smile Frequency (per min)',  min: 0, max: 10, step: 0.1,  ph: 'e.g. 2.5' },
  ];

  return (
    <div className="form-step active">
      <div className="step-header">
        <span className="module-badge">Step 4</span>
        <h2>Behavioral Analysis</h2>
        <p>
          Real-time behavior tracking — captures <strong>movements</strong>,
          <strong> response speed</strong>, and <strong>interaction patterns</strong>.
          Run a guided <strong>camera-based session</strong> so the form is filled
          automatically, or enter clinician-observed values manually.
        </p>
      </div>

      {mode === 'intro' && (
        <div className="behavioral-mode-picker">
          <button type="button" className="behavioral-mode-card behavioral-mode-card-primary"
            onClick={() => setMode('video')}>
            <div className="behavioral-mode-icon">🎥</div>
            <h3>Run Video Session (recommended)</h3>
            <p>
              The webcam records the child while you follow {VIDEO_TASKS.length} guided tasks
              (call name, eye contact, joint attention, imitation, etc.). Tap the event
              buttons as you observe — the system auto-fills every behavioral field.
            </p>
            <span className="behavioral-mode-tag">~3 minutes · auto-fills 12 fields</span>
          </button>
          <button type="button" className="behavioral-mode-card"
            onClick={() => setMode('manual')}>
            <div className="behavioral-mode-icon">📝</div>
            <h3>Enter Manually</h3>
            <p>
              Use clinician-observed estimates from a prior video, in-clinic notes, or
              behavioral video session. Numeric defaults will be imputed for any blank field.
            </p>
            <span className="behavioral-mode-tag">Skip the camera</span>
          </button>
        </div>
      )}

      {mode === 'video' && (
        <VideoBehavioralSession
          onApply={onApplySession}
          onCancel={() => setMode('manual')}
        />
      )}

      {mode === 'manual' && (
        <>
          <div className="info-banner" style={{ marginBottom: 16 }}>
            <strong>Verify the values below.</strong>{' '}
            They were auto-filled from your video session (if you ran one) or are blank for
            manual entry. Adjust any field before continuing to Collation &amp; Analysis.
            <button type="button" className="btn btn-sm btn-outline"
              style={{ marginLeft: 12 }}
              onClick={() => setMode('intro')}>
              ← Switch mode
            </button>
          </div>

      <h3 className="form-subheader">Movements</h3>
      <div className="form-grid">
        {movementBinary.map(([k, l]) => (
          <div key={k} className="form-group">
            <label>{l}</label>
            <RadioYesNo name={k} value={data[k]} onChange={(v) => setField(k, v)} />
          </div>
        ))}
        {movementNumeric.map((f) => (
          <NumberInput key={f.k} label={f.l} hint={f.hint} required={f.req}
            min={f.min} max={f.max} step={f.step} placeholder={f.ph}
            value={data[f.k]} onChange={(v) => setField(f.k, v)} error={errors[f.k]} />
        ))}
      </div>

      <h3 className="form-subheader">Response Speed</h3>
      <div className="form-grid">
        {responseFields.map((f) => (
          <NumberInput key={f.k} label={f.l} hint={f.hint} required={f.req}
            min={f.min} max={f.max} step={f.step} placeholder={f.ph}
            value={data[f.k]} onChange={(v) => setField(f.k, v)} error={errors[f.k]} />
        ))}
      </div>

      <h3 className="form-subheader">Interaction Patterns</h3>
      <div className="form-grid">
        {interactionFields.map((f) => (
          <NumberInput key={f.k} label={f.l} hint={f.hint} required={f.req}
            min={f.min} max={f.max} step={f.step} placeholder={f.ph}
            value={data[f.k]} onChange={(v) => setField(f.k, v)} error={errors[f.k]} />
        ))}
      </div>
        </>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 5 — Collation & Analysis
// Shows an animated processing state while /api/assessment/predict runs.
// The Assessment component triggers ML on enter and auto-advances to step 6.
// ---------------------------------------------------------------------------
function StepCollation({ submitting, hasPrediction }) {
  const stages = [
    { icon: '🔗', title: 'Merging Module Data',     desc: 'Combining inputs from screening, interview, developmental, and behavioral steps.' },
    { icon: '🧮', title: 'Feature Engineering',     desc: 'Computing composite scores and normalising features for the ML model.' },
    { icon: '🤖', title: 'Running ML Inference',    desc: 'LightGBM ensemble evaluating risk probability across all classes.' },
    { icon: '🔍', title: 'SHAP Pattern Analysis',   desc: 'Identifying which factors most influence the prediction.' },
  ];
  // Light pseudo-progress animation: cycle through stages every ~500ms.
  const [activeIdx, setActiveIdx] = useState(0);
  useEffect(() => {
    if (!submitting && hasPrediction) { setActiveIdx(stages.length); return; }
    const t = setInterval(() => {
      setActiveIdx((i) => Math.min(i + 1, stages.length - 1));
    }, 500);
    return () => clearInterval(t);
  }, [submitting, hasPrediction]);

  return (
    <div className="form-step active">
      <div className="step-header">
        <span className="module-badge">Step 5</span>
        <h2>Collation &amp; Analysis</h2>
        <p>
          All collected data is being combined and processed. Machine learning is applied to
          detect patterns and convert raw inputs into meaningful diagnostic insights.
        </p>
      </div>

      <div className="collation-stages">
        {stages.map((s, i) => {
          const done   = i < activeIdx;
          const active = i === activeIdx;
          const cls    = done ? 'collation-stage done' :
                         active ? 'collation-stage active' :
                                  'collation-stage';
          return (
            <div key={s.title} className={cls}>
              <div className="collation-icon" aria-hidden="true">
                {done ? '✓' : s.icon}
              </div>
              <div className="collation-body">
                <h4>{s.title}</h4>
                <p>{s.desc}</p>
              </div>
              <div className="collation-spinner">
                {active && <div className="spinner" aria-label="In progress" />}
              </div>
            </div>
          );
        })}
      </div>

      <div className="collation-note">
        <p>Please wait a moment — the diagnostic conclusion will appear automatically.</p>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 6 — Diagnostic Conclusion
// Wraps the existing ResultsPanel with a step header and badge.
// ---------------------------------------------------------------------------
function StepDiagnosticConclusion({ prediction, onReset, onGenerateReport }) {
  return (
    <div className="form-step active">
      <div className="step-header">
        <span className="module-badge">Step 6</span>
        <h2>Diagnostic Conclusion</h2>
        <p>
          Final output — risk classification, score breakdown, contributing factors, and
          clinical recommendations. Generate a full PDF report for sharing with clinicians.
        </p>
      </div>
      <ResultsPanel
        prediction={prediction}
        onReset={onReset}
        onGenerateReport={onGenerateReport}
      />
    </div>
  );
}

function ResultsPanel({ prediction, onReset, onGenerateReport }) {
  const gaugeRef = useRef(null);
  useEffect(() => {
    if (gaugeRef.current && typeof window.drawRiskGauge === 'function') {
      gaugeRef.current.id = 'riskGauge';
      window.drawRiskGauge(prediction.probability || 0, 'riskGauge');
    }
  }, [prediction]);

  const allProbs = prediction.all_class_probabilities || {};
  const colorMap = { 'Low Risk': '#28a745', 'Moderate Risk': '#ffc107', 'High Risk': '#dc3545' };
  const riskClass = prediction.risk_class;
  const labelClass = ['low', 'moderate', 'high'][riskClass] || '';
  const borderColor = ['#28a745', '#ffc107', '#dc3545'][riskClass] || '#1a73e8';
  const topFeats = (prediction.shap_explanation && prediction.shap_explanation.top_features) || [];
  const maxAbs = topFeats.length ? Math.max(...topFeats.map((f) => Math.abs(f.shap_value))) : 1;

  return (
    <div className="results-panel" style={{ display: 'block' }}>
      <div className="results-header">
        <h2>Assessment Results</h2>
        <button className="btn btn-outline btn-sm" onClick={onReset}>New Assessment</button>
      </div>

      <div className="risk-gauge-container">
        <canvas ref={gaugeRef} width="300" height="170"></canvas>
        <div className={'risk-label-display ' + labelClass}>{prediction.risk_label}</div>
        <div className="confidence-display">
          Model confidence: {((prediction.confidence || 0) * 100).toFixed(1)}%
        </div>
      </div>

      <div className="probability-bars">
        {Object.entries(allProbs).map(([label, p]) => {
          const pct = (p * 100).toFixed(1);
          const active = label === prediction.risk_label;
          return (
            <div key={label} className={'prob-bar-row ' + (active ? 'prob-bar-active' : '')}>
              <span className="prob-label">{label}</span>
              <div className="prob-bar-outer">
                <div className="prob-bar-fill" style={{ width: `${pct}%`, background: colorMap[label] || '#1a73e8' }} />
              </div>
              <span className="prob-value">{pct}%</span>
            </div>
          );
        })}
      </div>

      <div className="result-card" style={{ borderLeftColor: borderColor }}>
        <h3>Clinical Recommendation</h3>
        <p>{prediction.recommendation || ''}</p>
      </div>

      {topFeats.length > 0 && (
        <div className="shap-section">
          <h3>Top Contributing Factors</h3>
          {topFeats.slice(0, 10).map((f, i) => {
            const pct = maxAbs > 0 ? (Math.abs(f.shap_value) / maxAbs * 100).toFixed(1) : 0;
            const pos = f.direction === 'increases_risk';
            return (
              <div key={i} className="shap-feature-row">
                <span className="shap-feature-name">{f.feature.replace(/_/g, ' ')}</span>
                <div className="shap-bar-outer">
                  <div className={'shap-bar-fill ' + (pos ? 'shap-bar-pos' : 'shap-bar-neg')}
                    style={{ width: `${pct}%` }} />
                </div>
                <span className="shap-value">{f.shap_value >= 0 ? '+' : ''}{f.shap_value.toFixed(4)}</span>
              </div>
            );
          })}
        </div>
      )}

      <div className="result-actions">
        <button className="btn btn-primary" onClick={onGenerateReport}>Generate Full Report</button>
      </div>
    </div>
  );
}

// =============================================================================
// 7. Report page — load + render + PDF export
// =============================================================================
function Report() {
  const [params] = useSearchParams();
  const toast = useToast();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [reportIdInput, setReportIdInput] = useState('');
  const [exporting, setExporting] = useState(false);
  const reportRef = useRef(null);

  useEffect(() => {
    const rid = params.get('report');
    if (rid) {
      setReportIdInput(rid);
      loadById(rid);
      return;
    }
    const stored = sessionStorage.getItem('neuroinsight_report');
    if (stored) {
      try { setReport(JSON.parse(stored)); sessionStorage.removeItem('neuroinsight_report'); }
      catch (e) {}
    }
  }, []);

  // Re-render charts whenever report changes
  useEffect(() => {
    if (!report) return;
    const rs = report.risk_summary || {};
    if (typeof window.drawRiskGauge === 'function')
      window.drawRiskGauge(rs.probability || 0, 'reportRiskGauge');

    const modScores = report.module_scores || {};
    const radarLabels = Object.keys(modScores);
    const radarValues = radarLabels.map((k) => {
      const s = modScores[k].score;
      return typeof s === 'number' ? parseFloat((s * 100).toFixed(1)) : 0;
    });
    if (typeof window.drawRadarChart === 'function' && radarLabels.length)
      window.drawRadarChart(radarLabels, radarValues, 'moduleRadarChart');

    const fa = report.feature_analysis || {};
    const topFeatures = fa.top_contributing_features || [];
    if (topFeatures.length && typeof window.drawFeatureImportance === 'function') {
      const names = topFeatures.slice(0, 15).map((f) => f.feature);
      const vals  = topFeatures.slice(0, 15).map((f) => Math.abs(f.shap_value || 0));
      window.drawFeatureImportance(names, vals, 'featureImportanceChart');
    }
  }, [report]);

  const loadById = async (id) => {
    if (!id) return;
    setLoading(true);
    try {
      const res = await API.get(`/api/report/${id.toUpperCase()}`);
      if (!res.ok || !res.data.success) {
        toast.show(`Report not found: ${id}`, 'error');
        return;
      }
      setReport(res.data.report);
    } catch (err) {
      toast.show('Failed to load report.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const downloadPDF = async () => {
    if (!report || !reportRef.current) return;
    if (!window.jspdf || !window.html2canvas) {
      toast.show('PDF libraries not loaded.', 'error');
      return;
    }
    setExporting(true);
    toast.show('Generating PDF…', 'info', 2000);

    // Snapshot the current theme so we can switch to a print-friendly light copy
    const root = document.documentElement;
    const prevTheme = root.getAttribute('data-theme');
    root.setAttribute('data-theme', 'light');
    await new Promise((r) => setTimeout(r, 100));

    try {
      const target = reportRef.current;
      const canvas = await window.html2canvas(target, {
        scale: 2,
        backgroundColor: '#ffffff',
        useCORS: true,
        logging: false,
      });
      const imgData = canvas.toDataURL('image/png');
      const { jsPDF } = window.jspdf;
      const pdf = new jsPDF({ orientation: 'portrait', unit: 'pt', format: 'a4' });
      const pageW = pdf.internal.pageSize.getWidth();
      const pageH = pdf.internal.pageSize.getHeight();
      const imgW = pageW - 40;
      const imgH = (canvas.height * imgW) / canvas.width;

      // Multi-page split if the rendered report is taller than one page
      let heightLeft = imgH;
      let position = 20;
      pdf.addImage(imgData, 'PNG', 20, position, imgW, imgH);
      heightLeft -= (pageH - 40);
      while (heightLeft > 0) {
        position = heightLeft - imgH + 20;
        pdf.addPage();
        pdf.addImage(imgData, 'PNG', 20, position, imgW, imgH);
        heightLeft -= (pageH - 40);
      }

      const id = report.report_id || 'report';
      pdf.save(`NeuroInsight_Report_${id}.pdf`);
      toast.show('PDF downloaded.', 'success');
    } catch (err) {
      console.error(err);
      toast.show('PDF export failed.', 'error');
    } finally {
      root.setAttribute('data-theme', prevTheme || 'light');
      setExporting(false);
    }
  };

  return (
    <>
      <Navbar />
      <main className="report-main">
        {!report && (
          <div className="container container-narrow" style={{ paddingTop: 60 }}>
            <div className="card text-center">
              <h2>View Diagnostic Report</h2>
              <p>Enter a Report ID to load a saved report, or generate one from the Assessment page.</p>
              <div className="report-load-form">
                <input type="text" className="form-control" maxLength="8"
                  placeholder="Enter Report ID (e.g. AB12CD34)"
                  style={{ textTransform: 'uppercase', letterSpacing: 2, fontSize: '1.2rem', textAlign: 'center' }}
                  value={reportIdInput}
                  onChange={(e) => setReportIdInput(e.target.value.toUpperCase())}
                  onKeyDown={(e) => { if (e.key === 'Enter') loadById(reportIdInput); }}
                />
                <button className="btn btn-primary" onClick={() => loadById(reportIdInput)} disabled={loading}>
                  {loading ? 'Loading…' : 'Load Report'}
                </button>
              </div>
              <p className="field-hint" style={{ marginTop: 12 }}>
                Or generate a report from the <Link to="/assessment">Assessment</Link> page.
              </p>
            </div>
          </div>
        )}

        {report && (
          <ReportView report={report} reportRef={reportRef}
            onDownloadPDF={downloadPDF} exporting={exporting}
            onClear={() => { setReport(null); setReportIdInput(''); }} />
        )}
      </main>
      <Footer />
    </>
  );
}

function ReportView({ report, reportRef, onDownloadPDF, exporting, onClear }) {
  const rs = report.risk_summary || {};
  const pi = report.patient_info || {};
  const fa = report.feature_analysis || {};
  const ma = report.model_agreement || {};
  const notes = report.clinical_notes || [];
  const recs = report.recommendations || [];
  const pdf  = report.pdf_record || null;
  const allProbs = rs.all_probabilities || {};
  const colorMap = { 'Low Risk': '#28a745', 'Moderate Risk': '#ffc107', 'High Risk': '#dc3545' };

  const rows = [
    ['Name',             pi.name || 'Anonymous'],
    ['Date of Birth',    pi.date_of_birth || 'N/A'],
    ['Age',              pi.age ? `${pi.age} years` : 'N/A'],
    ['Gender',           pi.gender || 'N/A'],
    ['Referral',         pi.referral_source || 'N/A'],
    ['Medical History',  pi.medical_history && pi.medical_history !== 'Not provided' ? pi.medical_history : 'Not provided'],
    ['Assessed',         pi.assessment_date || 'N/A'],
  ];
  const riskColor = (c) => ({ 0: '#28a745', 1: '#ffc107', 2: '#dc3545' }[c] || '#6c757d');

  return (
    <>
      <div className="container no-print" style={{ paddingTop: 16, display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
        <button className="btn btn-outline btn-sm" onClick={onClear}>Load Different Report</button>
        <button className="btn btn-primary" onClick={onDownloadPDF} disabled={exporting}>
          {exporting ? 'Exporting…' : 'Download PDF'}
        </button>
      </div>

      <div className="report-content" ref={reportRef}>
        <div className="container">
          <div className="report-header card print-header">
            <div className="report-header-left">
              <div className="report-logo">
                <BrandLogo size={40} />
                <div>
                  <strong>NeuroInsight</strong>
                  <div style={{ fontSize: '0.75rem', color: '#666' }}>ASD Assessment System</div>
                </div>
              </div>
              <h1>Diagnostic Assessment Report</h1>
              <div className="report-meta">
                <span>Report ID: <strong>{report.report_id || 'N/A'}</strong></span> &nbsp;|&nbsp;{' '}
                <span>Date: <strong>{pi.assessment_date || ''}</strong></span> &nbsp;|&nbsp;{' '}
                <span>Model: <strong>{fa.model_used || 'LightGBM'}</strong></span>
              </div>
            </div>
            <div className="report-header-right">
              <div className="risk-badge-large" style={{ backgroundColor: rs.risk_color || '#6c757d' }}>
                {rs.risk_label || 'Unknown'}
              </div>
            </div>
          </div>

          <div className="report-grid-2">
            <div className="card">
              <h3 className="card-title">Patient Information</h3>
              <table className="info-table">
                <tbody>
                  {rows.map(([k, v]) => (
                    <tr key={k}><td className="info-key">{k}</td><td>{v}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="card">
              <h3 className="card-title">Risk Summary</h3>
              <canvas id="reportRiskGauge" width="280" height="160"></canvas>
              <div className="probability-bars" style={{ marginTop: 12 }}>
                {Object.entries(allProbs).map(([label, p]) => {
                  const pct = (p * 100).toFixed(1);
                  const active = label === rs.risk_label;
                  return (
                    <div key={label} className={'prob-bar-row ' + (active ? 'prob-bar-active' : '')}>
                      <span className="prob-label">{label}</span>
                      <div className="prob-bar-outer">
                        <div className="prob-bar-fill" style={{ width: `${pct}%`, background: colorMap[label] || '#1a73e8' }} />
                      </div>
                      <span className="prob-value">{pct}%</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          <div className="card">
            <h3 className="card-title">Module Scores Overview</h3>
            <div className="chart-container" style={{ maxWidth: 500, margin: '0 auto' }}>
              <canvas id="moduleRadarChart"></canvas>
            </div>
          </div>

          {pdf && (
            <div className="card">
              <h3 className="card-title">Patient Record (PDF) Analysis</h3>
              <div className="report-pdf-meta">
                <strong>{pdf.filename}</strong>
                {' · '}evidence score{' '}
                <strong>{(pdf.evidence_score || 0).toFixed(2)}</strong>
              </div>
              <p className="report-pdf-summary">{pdf.summary || 'No summary available.'}</p>

              {Object.keys(pdf.flag_counts || {}).length > 0 && (
                <div className="report-pdf-flags">
                  <strong>Detected risk flags:</strong>
                  <ul>
                    {Object.entries(pdf.flag_counts).map(([flag, n]) => (
                      <li key={flag}>
                        {flag.replace(/_/g, ' ')} — {n} mention{n === 1 ? '' : 's'}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {(pdf.matches || []).length > 0 && (
                <table className="info-table" style={{ marginTop: 12 }}>
                  <thead>
                    <tr>
                      <th style={{ width: 110 }}>Category</th>
                      <th style={{ width: 220 }}>Phrase</th>
                      <th>Snippet</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pdf.matches.map((m, i) => (
                      <tr key={i}>
                        <td>{m.category}</td>
                        <td><em>{m.phrase}</em></td>
                        <td style={{ fontSize: '0.85em', color: '#666' }}>{m.snippet}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}

          <div className="card">
            <h3 className="card-title">Top Contributing Features (SHAP)</h3>
            <div className="chart-container">
              <canvas id="featureImportanceChart"></canvas>
            </div>
          </div>

          <div className="card">
            <h3 className="card-title">Clinical Notes</h3>
            <ul className="clinical-notes-list">
              {notes.length ? notes.map((n, i) => <li key={i}>{n}</li>) : <li>No specific notes.</li>}
            </ul>
          </div>

          <div className="card">
            <h3 className="card-title">Clinical Recommendations</h3>
            <ul className="recommendations-list">
              {recs.length ? recs.map((r, i) => <li key={i}>{r}</li>) : <li>No recommendations.</li>}
            </ul>
          </div>

          {ma.individual_predictions && (
            <div className="card no-print">
              <h3 className="card-title">Model Agreement</h3>
              <div className="agreement-summary">
                <p>Agreement Rate: <strong>{((ma.agreement_rate || 0) * 100).toFixed(0)}%</strong> ({ma.agreeing_models}/{ma.n_models} models agree)</p>
                <table className="info-table">
                  <tbody>
                    {Object.entries(ma.individual_predictions).map(([model, pred]) => (
                      <tr key={model}>
                        <td>{model}</td>
                        <td><span className="badge-inline" style={{ background: riskColor(pred.risk_class) }}>{pred.risk_label}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="disclaimer-box">
            <strong>Disclaimer:</strong> This report is generated by an AI-assisted tool and must
            be reviewed by a qualified healthcare professional. It does not constitute a formal
            clinical diagnosis.
          </div>
        </div>
      </div>
    </>
  );
}

// =============================================================================
// 8. Root: Router
// =============================================================================
function Router() {
  const route = useHashRoute();
  const path = route.path;
  if (path === '/assessment') return <Assessment />;
  if (path === '/report') return <Report />;
  return <Home />;
}

function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <Router />
      </ToastProvider>
    </ThemeProvider>
  );
}

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);
