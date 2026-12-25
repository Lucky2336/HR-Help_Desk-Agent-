import { useEffect, useRef, useState } from 'react';

const API = import.meta.env.VITE_API_URL || '';

const SUGGESTIONS = [
  'How many annual leave days do I have left?',
  'What is the work-from-home policy?',
  'How do I report a lost company laptop?',
  'Create an IT ticket: my VPN is not connecting.',
];

async function apiRequest(path, { method = 'GET', token, body } = {}) {
  const response = await fetch(`${API}${path}`, {
    method,
    headers: {
      ...(body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }

  return data;
}

function formatMessage(text) {
  const chunks = String(text || '').split(/(\*\*[^*]+\*\*)/g);

  return chunks.map((chunk, index) =>
    chunk.startsWith('**') && chunk.endsWith('**') ? (
      <strong key={index}>{chunk.slice(2, -2)}</strong>
    ) : (
      <span key={index}>{chunk}</span>
    )
  );
}

function App() {
  const [employees, setEmployees] = useState([]);
  const [employee, setEmployee] = useState(null);

  const [token, setToken] = useState(
    sessionStorage.getItem('peopleops_token') || ''
  );

  const [employeeId, setEmployeeId] = useState('E102');
  const [accessCode, setAccessCode] = useState('');
  const [loginError, setLoginError] = useState('');

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const [listening, setListening] = useState(false);
  const [voiceSupported, setVoiceSupported] = useState(false);

  // Scroll ONLY the conversation container.
  const chatAreaRef = useRef(null);
  const recognitionRef = useRef(null);

  // Fetch demo employees and detect browser voice support.
  useEffect(() => {
    apiRequest('/api/demo/employees')
      .then((data) => setEmployees(data.employees || []))
      .catch((err) => {
        setLoginError(`Backend connection: ${err.message}`);
      });

    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    setVoiceSupported(
      Boolean(SpeechRecognition && window.speechSynthesis)
    );
  }, []);

  // Keep the latest message visible without scrolling the whole page.
  useEffect(() => {
    const chatArea = chatAreaRef.current;

    if (!chatArea) return;

    chatArea.scrollTo({
      top: chatArea.scrollHeight,
      behavior: 'smooth',
    });
  }, [messages, busy]);

  // Verify the existing login token.
  useEffect(() => {
    if (!token) return;

    apiRequest('/api/me', { token })
      .then((data) => setEmployee(data.employee))
      .catch(() => {
        sessionStorage.removeItem('peopleops_token');
        setToken('');
        setEmployee(null);
      });
  }, [token]);

  // Login.
  async function login(event) {
    event.preventDefault();
    setLoginError('');

    try {
      const data = await apiRequest('/api/demo/login', {
        method: 'POST',
        body: {
          employee_id: employeeId,
          access_code: accessCode,
        },
      });

      sessionStorage.setItem('peopleops_token', data.access_token);

      setToken(data.access_token);
      setEmployee(data.employee);
      setMessages([]);
      setAccessCode('');
    } catch (err) {
      setLoginError(err.message);
    }
  }

  // Logout.
  function logout() {
    sessionStorage.removeItem('peopleops_token');

    setToken('');
    setEmployee(null);
    setMessages([]);
    setError('');
  }

  // Send chat message.
  async function sendMessage(text = input, speakReply = false) {
    const message = text.trim();

    if (!message || busy) return;

    setInput('');
    setError('');
    setBusy(true);

    setMessages((current) => [
      ...current,
      {
        role: 'user',
        content: message,
      },
    ]);

    try {
      const data = await apiRequest('/api/chat', {
        method: 'POST',
        token,
        body: { message },
      });

      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content: data.answer,
          sources: data.sources || [],
          route: data.route,
        },
      ]);

      if (speakReply) {
        speak(data.answer);
      }
    } catch (err) {
      setError(err.message);

      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          content:
            'I could not complete that request. Check the service configuration and try again.',
          sources: [],
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  // Voice input.
  function startVoice() {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError(
        'Speech recognition is not supported in this browser. Try Chrome or Edge.'
      );
      return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => setListening(true);

    recognition.onend = () => setListening(false);

    recognition.onerror = (event) => {
      setListening(false);
      setError(`Voice input error: ${event.error}`);
    };

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;

      setInput(transcript);
      sendMessage(transcript, true);
    };

    recognitionRef.current = recognition;
    recognition.start();
  }

  // Voice output.
  function speak(text) {
    if (!window.speechSynthesis) return;

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);

    utterance.lang = 'en-IN';
    utterance.rate = 1;

    window.speechSynthesis.speak(utterance);
  }

  // Login screen.
  if (!token || !employee) {
    return (
      <main className="login-shell">
        <div className="login-card">
          <div className="brand-mark">P</div>

          <div className="eyebrow">PEOPLE OPERATIONS</div>

          <h1>
            Your workplace, <span>made simpler.</span>
          </h1>

          <p className="muted">
            A secure demo assistant for HR policies, employee
            self-service and IT support.
          </p>

          <form onSubmit={login} className="login-form">
            <label>Demo employee</label>

            <select
              value={employeeId}
              onChange={(event) => setEmployeeId(event.target.value)}
            >
              {employees.map((item) => (
                <option
                  key={item.employee_id}
                  value={item.employee_id}
                >
                  {item.employee_id} · {item.display_name} —{' '}
                  {item.department}
                </option>
              ))}
            </select>

            <label>Demo access code</label>

            <input
              value={accessCode}
              onChange={(event) => setAccessCode(event.target.value)}
              type="password"
              placeholder="Enter demo access code"
              required
            />

            <button className="primary-button" type="submit">
              Continue to assistant <span>→</span>
            </button>
          </form>

          {loginError && (
            <div className="alert">{loginError}</div>
          )}

          <div className="demo-note">
            <strong>Demo environment</strong>
            <br />
            Use fictional employee records only. The access code
            is configured by the project owner.
          </div>
        </div>
      </main>
    );
  }

  // Main application.
  return (
    <>
      {/* Prevent document-level scrolling. */}
      <style>{`
        html,
        body,
        #root {
          width: 100%;
          height: 100%;
          margin: 0;
          overflow: hidden !important;
        }

        body {
          min-height: 0 !important;
        }
      `}</style>

      <div
        className="app-shell"
        style={{
          display: 'flex',
          width: '100%',
          height: '100dvh',
          minHeight: 0,
          overflow: 'hidden',
        }}
      >
        {/* FIXED SIDEBAR */}
        <aside
          className="sidebar"
          style={{
            height: '100%',
            minHeight: 0,
            overflowY: 'auto',
            overflowX: 'hidden',
            overscrollBehavior: 'contain',
            flexShrink: 0,
          }}
        >
          <div
            className="brand-row"
            style={{
              position: 'sticky',
              top: 0,
              zIndex: 10,
              background: '#fff',
              flexShrink: 0,
            }}
          >
            <div className="brand-mark small">P</div>

            <div>
              <strong>PeopleOps</strong>
              <small>HR + IT ASSISTANT</small>
            </div>
          </div>

          <div className="side-label">YOUR WORKSPACE</div>

          <div className="nav-item active">
            <span>✦</span> Ask PeopleOps
          </div>

          <div className="side-label space-top">
            QUICK QUESTIONS
          </div>

          {SUGGESTIONS.map((item) => (
            <button
              key={item}
              className="suggestion-link"
              onClick={() => sendMessage(item)}
              disabled={busy}
            >
              {item}
            </button>
          ))}

          <div className="sidebar-bottom">
            <div className="security-note">
              <span>◈</span>

              <div>
                <strong>Privacy protected</strong>
                <small>
                  Employee data is limited to your demo account.
                </small>
              </div>
            </div>

            <button
              className="logout-button"
              onClick={logout}
            >
              ↗ Sign out
            </button>
          </div>
        </aside>

        {/* MAIN PANEL */}
        <main
          className="main-panel"
          style={{
            height: '100%',
            minHeight: 0,
            minWidth: 0,
            overflow: 'hidden',
            display: 'flex',
            flexDirection: 'column',
            flex: 1,
          }}
        >
          {/* FIXED HEADER */}
          <header
            className="topbar"
            style={{
              flexShrink: 0,
            }}
          >
            <div>
              <div className="eyebrow">EMPLOYEE SUPPORT</div>
              <h2>Ask PeopleOps</h2>
            </div>

            <div className="profile-chip">
              <div className="avatar">
                {employee.display_name?.charAt(0) || 'E'}
              </div>

              <div>
                <strong>{employee.display_name}</strong>
                <small>
                  {employee.employee_id} · {employee.department}
                </small>
              </div>

              <span className="online-dot" />
            </div>
          </header>

          {/* ONLY THIS SECTION SCROLLS */}
          <section
            ref={chatAreaRef}
            className="chat-area"
            style={{
              flex: '1 1 0%',
              minHeight: 0,
              overflowY: 'auto',
              overflowX: 'hidden',
              overscrollBehavior: 'contain',
              alignItems: 'flex-start',
              scrollBehavior: 'smooth',
            }}
          >
            {messages.length === 0 ? (
              <div className="welcome-wrap">
                <div className="welcome-icon">✦</div>

                <div className="eyebrow">
                  HELLO,{' '}
                  {employee.display_name.split(' ')[0].toUpperCase()}
                </div>

                <h1>
                  How can I help
                  <br />
                  <span>you today?</span>
                </h1>

                <p className="muted welcome-copy">
                  Get clear answers from company policies, check
                  your own leave balance, or raise an HR/IT support ticket.
                </p>

                <div className="prompt-grid">
                  {SUGGESTIONS.map((item, index) => (
                    <button
                      key={item}
                      className="prompt-card"
                      onClick={() => sendMessage(item)}
                      disabled={busy}
                    >
                      <span>
                        {['◷', '⌂', '⌘', '＋'][index]}
                      </span>

                      {item}

                      <b>↗</b>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="message-list">
                {messages.map((message, index) => (
                  <div
                    className={`message-row ${message.role}`}
                    key={`${message.role}-${index}`}
                  >
                    {message.role === 'assistant' && (
                      <div className="message-avatar">✦</div>
                    )}

                    <div className="message-content">
                      <div className="message-name">
                        {message.role === 'user'
                          ? 'You'
                          : 'PeopleOps Assistant'}
                      </div>

                      <div className="message-bubble">
                        {formatMessage(message.content)}
                      </div>

                      {message.sources?.length > 0 && (
                        <div className="sources">
                          <span className="source-label">
                            SOURCES
                          </span>

                          {message.sources.map((source) => (
                            <span
                              className="source-pill"
                              key={source.id}
                            >
                              {source.citation}
                            </span>
                          ))}
                        </div>
                      )}

                      {message.role === 'assistant' &&
                        voiceSupported && (
                          <button
                            className="speak-button"
                            onClick={() => speak(message.content)}
                          >
                            ▶ Listen to answer
                          </button>
                        )}
                    </div>
                  </div>
                ))}

                {busy && (
                  <div className="typing-row">
                    <div className="message-avatar">✦</div>

                    <div className="typing">
                      <i />
                      <i />
                      <i />
                    </div>

                    <span>Checking your request…</span>
                  </div>
                )}
              </div>
            )}
          </section>

          {/* FIXED BOTTOM COMPOSER */}
          <footer
            className="composer-wrap"
            style={{
              flexShrink: 0,
            }}
          >
            {error && (
              <div className="inline-error">{error}</div>
            )}

            <form
              className="composer"
              onSubmit={(event) => {
                event.preventDefault();
                sendMessage();
              }}
            >
              <textarea
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (
                    event.key === 'Enter' &&
                    !event.shiftKey
                  ) {
                    event.preventDefault();
                    sendMessage();
                  }
                }}
                placeholder="Ask about HR policies, leave, or IT support…"
                rows="1"
                disabled={busy}
              />

              <div className="composer-actions">
                <span className="composer-hint">
                  Enter to send · Shift + Enter for a new line
                </span>

                <div className="action-buttons">
                  {voiceSupported && (
                    <button
                      type="button"
                      className={`mic-button ${
                        listening ? 'listening' : ''
                      }`}
                      onClick={startVoice}
                      title="Speak your question"
                    >
                      {listening ? '●' : '♩'}
                    </button>
                  )}

                  <button
                    type="submit"
                    className="send-button"
                    disabled={!input.trim() || busy}
                    title="Send message"
                  >
                    ↑
                  </button>
                </div>
              </div>
            </form>

            <div className="disclaimer">
              AI-generated guidance based on demo policies.
              Confirm important decisions with HR or IT.
            </div>
          </footer>
        </main>
      </div>
    </>
  );
}

export default App;