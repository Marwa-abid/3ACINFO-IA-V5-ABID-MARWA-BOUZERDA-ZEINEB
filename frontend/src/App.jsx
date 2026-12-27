import { useEffect, useState } from 'react';
import {
  Bell,
  Briefcase,
  Eye,
  EyeOff,
  FileText,
  Globe,
  Home as HomeIcon,
  Lock,
  LogOut,
  Mail,
  Moon,
  Sun,
  Sparkles,
  User as UserIcon,
} from 'lucide-react';
import { api } from './api';
import { Globe3D } from './Globe3D';
import { BrandMark } from './ui';
import { Assistant, Destinations, Documents, Home, NotificationsPage, Profile, Trips } from './pages';

const QUICK_ACCOUNTS = [
  { label: 'Zeineb', identifier: 'zeineb', pass: '1234' },
  { label: 'Marwa', identifier: 'marwa', pass: '1234' },
  { label: 'Anas', identifier: 'anas', pass: 'Demo1234!' },
];

const NAV_ICONS = {
  Accueil: <HomeIcon size={18} strokeWidth={2} />,
  'Mes voyages': <Briefcase size={18} strokeWidth={2} />,
  'Assistant IA': <Sparkles size={18} strokeWidth={2} />,
  Destinations: <Globe size={18} strokeWidth={2} />,
  Notifications: <Bell size={18} strokeWidth={2} />,
  Profil: <UserIcon size={18} strokeWidth={2} />,
  Documents: <FileText size={18} strokeWidth={2} />,
};

function capitalize(str) {
  const s = (str || '').trim();
  return s ? s[0].toUpperCase() + s.slice(1) : 'Voyageur';
}

function ThemeToggle() {
  const [theme, setTheme] = useState(() => localStorage.getItem('mz_theme') || 'light');
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('mz_theme', theme);
  }, [theme]);
  return (
    <button type="button" className="theme" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
      {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
      <span>{theme === 'dark' ? 'Mode clair' : 'Mode sombre'}</span>
    </button>
  );
}

function Login({ done }) {
  const [reg, setReg] = useState(false);
  const [identifier, setIdentifier] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [remember, setRemember] = useState(true);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setErr('');
    try {
      const rawId = identifier.trim();
      let loginUsername = rawId;
      if (reg) {
        const email = rawId.includes('@') ? rawId : `${rawId.toLowerCase().replace(/\s+/g, '')}@marzeitrip.ma`;
        const name = fullName.trim() || capitalize(rawId.split('@')[0]);
        await api('/auth/register', { method: 'POST', body: { email, full_name: name, password } });
        loginUsername = email;
      }
      const r = await api('/auth/login', {
        method: 'POST',
        body: new URLSearchParams({ username: loginUsername, password }),
      });
      const storage = remember ? localStorage : sessionStorage;
      sessionStorage.setItem('token', r.access_token);
      sessionStorage.setItem('user', JSON.stringify(r.user));
      if (remember) {
        storage.setItem('mz_last_user', loginUsername);
      }
      done(r.user);
    } catch (x) {
      setErr(x.message);
    }
    setBusy(false);
  }

  return (
    <main className="login-shell">
      <ThemeToggle />
      <img src="/design/plane.webp" alt="" className="login-plane" />
      <div className="login-stars" aria-hidden="true" />

      <section className="login-stage">
        <div className="login-left">
          <div className="login-brand-row">
            <BrandMark className="login-logo" />
            <div>
              <b className="login-brand-name">MarZeitrip</b>
              <span>Plan. Discover. Experience.</span>
            </div>
          </div>

          <div className="login-globe-box">
            <Globe3D size={300} showHint={false} />
          </div>

          <div className="login-headline">
            <h1>
              Votre prochaine aventure
              <br />
              commence ici
            </h1>
            <p>Un compagnon de voyage intelligent pour vos séjours, budgets et découvertes.</p>
          </div>
        </div>

        <form className="auth-card" onSubmit={submit}>
          <div className="auth-title">
            <h2>{reg ? 'Créer un compte' : 'Bon retour !'}</h2>
            <p className="muted">
              {reg
                ? 'Créez votre accès personnel en quelques secondes.'
                : 'Connectez-vous pour continuer votre voyage !'}
            </p>
          </div>

          {!reg && (
            <div className="quick-chips" aria-label="Comptes rapides">
              <span>Accès rapide :</span>
              {QUICK_ACCOUNTS.map((acc) => (
                <button
                  key={acc.identifier}
                  type="button"
                  className="chip"
                  onClick={() => {
                    setErr('');
                    setIdentifier(acc.identifier);
                    setPassword(acc.pass);
                  }}
                >
                  {acc.label} <small>(••••)</small>
                </button>
              ))}
            </div>
          )}

          {reg && (
            <div className="input-icon-wrap">
              <span className="in-ico" aria-hidden="true"><UserIcon size={17} /></span>
              <input
                name="full_name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Nom complet (ex : Zeineb, Marwa...)"
                minLength="2"
              />
            </div>
          )}

          <div className="input-icon-wrap">
            <span className="in-ico" aria-hidden="true"><Mail size={17} /></span>
            <input
              name="identifier"
              type="text"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder={reg ? 'Identifiant ou e-mail (ex : zeineb)' : 'Identifiant ou e-mail (zeineb, marwa...)'}
              required
            />
          </div>

          <div className="input-icon-wrap">
            <span className="in-ico" aria-hidden="true"><Lock size={17} /></span>
            <input
              name="password"
              type={showPass ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Mot de passe (••••)"
              required
              minLength="4"
            />
            <button
              type="button"
              className="eye-btn"
              aria-label={showPass ? 'Masquer' : 'Afficher'}
              onClick={() => setShowPass(!showPass)}
            >
              {showPass ? <EyeOff size={17} /> : <Eye size={17} />}
            </button>
          </div>

          {!reg && (
            <div className="auth-row">
              <label className="check-label">
                <input
                  type="checkbox"
                  checked={remember}
                  onChange={(e) => setRemember(e.target.checked)}
                />
                <span>Se souvenir de moi</span>
              </label>
              <span className="muted small">Mot de passe masqué ••••</span>
            </div>
          )}

          {err && <p className="err" role="alert">{err}</p>}

          <button className="btn-violet" disabled={busy}>
            {busy ? 'Décollage en cours…' : reg ? 'Créer mon compte' : 'Se connecter'}
          </button>

          <p className="auth-switch">
            {reg ? 'Vous avez déjà un compte ? ' : 'Pas encore de compte ? '}
            <button
              type="button"
              className="btn-link"
              onClick={() => {
                setReg(!reg);
                setErr('');
              }}
            >
              {reg ? 'Se connecter' : 'Créer un compte'}
            </button>
          </p>
        </form>
      </section>
    </main>
  );
}

export default function App() {
  const [user, setUser] = useState(() => JSON.parse(sessionStorage.getItem('user')));
  const [tab, setTab] = useState('Accueil');
  const [unread, setUnread] = useState(0);
  const [destSearch, setDestSearch] = useState('');
  const [tripSubTab, setTripSubTab] = useState('upcoming');

  async function refreshUnread() {
    if (!sessionStorage.getItem('token')) return;
    try {
      const c = await api('/notifications/unread-count');
      setUnread(c.count || 0);
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    if (user) refreshUnread();
  }, [user, tab]);

  if (!user) return <Login done={setUser} />;

  const navItems = ['Accueil', 'Mes voyages', 'Assistant IA', 'Destinations', 'Notifications', 'Profil'];
  if (user.role === 'admin') navItems.push('Documents');

  const navigate = (nextTab, opts = {}) => {
    if (opts.query !== undefined) setDestSearch(opts.query);
    if (opts.tripTab) setTripSubTab(opts.tripTab);
    setTab(nextTab);
  };

  const renderPage = () => {
    switch (tab) {
      case 'Accueil':
        return <Home user={user} navigate={navigate} />;
      case 'Mes voyages':
        return <Trips user={user} navigate={navigate} initialTab={tripSubTab} />;
      case 'Assistant IA':
        return <Assistant user={user} navigate={navigate} />;
      case 'Destinations':
        return <Destinations user={user} initialQuery={destSearch} />;
      case 'Notifications':
        return <NotificationsPage onUpdated={refreshUnread} />;
      case 'Profil':
        return <Profile user={user} />;
      case 'Documents':
        return <Documents />;
      default:
        return <Home user={user} navigate={navigate} />;
    }
  };

  return (
    <div className="workspace-shell">
      <aside className="sidebar">
        <div className="sidebar-top">
          <button type="button" className="sidebar-brand" onClick={() => navigate('Accueil')}>
            <BrandMark className="sidebar-logo" />
            <span>MarZeitrip</span>
          </button>

          <nav className="sidebar-nav" aria-label="Navigation principale">
            {navItems.map((name) => (
              <button
                key={name}
                type="button"
                className={tab === name ? 'side-link on' : 'side-link'}
                onClick={() => navigate(name)}
              >
                <span className="side-ico">{NAV_ICONS[name]}</span>
                <span className="side-txt">{name}</span>
                {name === 'Notifications' && unread > 0 && (
                  <span className="side-badge">{unread}</span>
                )}
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-foot">
          <ThemeToggle />
          <div className="side-user">
            <span className="side-avatar">{user.full_name?.[0]?.toUpperCase() || 'M'}</span>
            <div>
              <b>{user.full_name}</b>
              <small>{user.role}</small>
            </div>
          </div>
          <button
            type="button"
            className="side-logout"
            onClick={() => {
              sessionStorage.clear();
              setUser(null);
            }}
          >
            <LogOut size={16} /> <span>Déconnexion</span>
          </button>
        </div>
      </aside>

      <main key={tab} className={`main-canvas page-${tab.split(' ')[0].toLowerCase()}`}>
        {renderPage()}
      </main>
    </div>
  );
}
