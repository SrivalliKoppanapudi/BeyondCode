import { useEffect, useState } from 'react';
import {
  Sparkles,
  LayoutDashboard,
  MessageCircle,
  Droplets,
  BookOpen,
  CalendarRange,
  TrendingUp,
  Sunset,
  ChartNoAxesCombined,
  Settings2,
  ChevronRight,
  ArrowUpRight,
  MoreHorizontal,
  BriefcaseBusiness,
  Leaf,
  Moon,
  Sun,
} from 'lucide-react';
import { Button } from './components/ui/button';
import { ConfirmDialog } from './components/ui/dialog';
import {
  initialPlan,
  notes as seedNotes,
  demoDate,
  type Page,
} from './lib/mock-data';
import { Today } from './features/Today';
import { Planner } from './features/Planner';
import { Routines } from './features/Hydration';
import { Journal } from './features/Journal';
import { Assistant } from './features/Assistant';
import { Growth } from './features/Growth';
import { Review } from './features/Review';
import { Settings } from './features/Settings';
import { Login } from './features/Login';
import {
  readAppearance,
  resolveAppearance,
  type Appearance,
} from './lib/appearance';
const navigation = [
  { id: 'today', label: 'Today', icon: LayoutDashboard },
  { id: 'assistant', label: 'AI assistant', icon: MessageCircle },
  { id: 'routines', label: 'Habits & hydration', icon: Droplets },
  { id: 'journal', label: 'Work journal', icon: BookOpen },
  { id: 'planner', label: 'Adaptive planner', icon: CalendarRange },
  { id: 'growth', label: 'Career growth', icon: TrendingUp },
  { id: 'personal', label: 'Personal space', icon: Sunset },
  { id: 'review', label: 'Weekly review', icon: ChartNoAxesCombined },
  { id: 'settings', label: 'Settings', icon: Settings2 },
] satisfies { id: Page; label: string; icon: typeof Sparkles }[];
function pageFromHash(): Page {
  const key = window.location.hash.slice(1);
  return navigation.find((item) => item.id === key)?.id ?? 'today';
}
export default function App() {
  const [name, setName] = useState<string | null>(null);
  const [page, setPage] = useState<Page>(pageFromHash);
  const [personal, setPersonal] = useState(false);
  const [appearance, setAppearance] = useState<Appearance>(() => {
    try {
      return readAppearance(localStorage.getItem('beyondcode-appearance'));
    } catch {
      return 'system';
    }
  });
  const [systemDark, setSystemDark] = useState(
    () => window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false,
  );
  const [assistantDraft, setAssistantDraft] = useState('');
  const [goal, setGoal] = useState('Become a confident system designer');
  const [completed, setCompleted] = useState([
    'HTTP & networking',
    'Database indexing',
    'Concurrency fundamentals',
  ]);
  const resolvedAppearance = resolveAppearance(appearance, systemDark);
  useEffect(() => {
    const media = window.matchMedia?.('(prefers-color-scheme: dark)');
    if (!media) return;
    const change = (event: MediaQueryListEvent) => setSystemDark(event.matches);
    media.addEventListener('change', change);
    return () => media.removeEventListener('change', change);
  }, []);
  useEffect(() => {
    try {
      localStorage.setItem('beyondcode-appearance', appearance);
    } catch {
      /* Storage may be unavailable. */
    }
  }, [appearance]);
  const [plan, setPlan] = useState(initialPlan);
  const [notes, setNotes] = useState(seedNotes);
  const [logs, setLogs] = useState([250, 250, 250, 250, 250]);
  const [target, setTarget] = useState(2000);
  const [serving, setServing] = useState(250);
  const [memories, setMemories] = useState<string[]>([
    'I prefer short evening study sessions.',
  ]);
  const [notice, setNotice] = useState('');
  const [more, setMore] = useState(false);
  useEffect(() => {
    const listener = () => setPage(pageFromHash());
    window.addEventListener('hashchange', listener);
    return () => window.removeEventListener('hashchange', listener);
  }, []);
  const navigate = (next: Page) => {
    setPage(next);
    window.location.hash = next;
    setMore(false);
    if (next === 'personal') {
      setPersonal(true);
      setNotice(
        'Personal mode. Optional work alerts are suppressed in this demo.',
      );
    }
    window.scrollTo({ top: 0 });
  };
  const mode = () => {
    setPersonal(!personal);
    setNotice(
      personal
        ? 'Work mode resumed.'
        : 'Personal mode. Optional work alerts are suppressed in this demo.',
    );
  };
  const reset = () => {
    setName(null);
    setPage('today');
    window.location.hash = 'today';
    setPlan(initialPlan);
    setNotes(seedNotes);
    setLogs([250, 250, 250, 250, 250]);
    setTarget(2000);
    setServing(250);
    setMemories(['I prefer short evening study sessions.']);
    setPersonal(false);
    setNotice('');
  };
  if (!name)
    return (
      <Login
        onComplete={(value) => {
          setName(value.trim());
          navigate('today');
        }}
      />
    );
  return (
    <div
      className="app"
      data-theme={personal ? 'personal' : 'work'}
      data-appearance={resolvedAppearance}
    >
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <aside className="sidebar">
        <a
          className="brand"
          href="#today"
          onClick={(e) => {
            e.preventDefault();
            navigate('today');
          }}
        >
          <span className="brand-symbol">
            <Sparkles size={21} />
          </span>
          Beyond<span className="font-normal">Code</span>
          <span className="brand-period">.</span>
        </a>
        <div className="workspace-label">
          <span className="workspace-avatar">A</span>
          <span>
            My workspace<small>Personal workspace</small>
          </span>
          <ChevronRight size={14} />
        </div>
        <p className="nav-caption">YOUR EVERYDAY</p>
        <nav aria-label="Main navigation">
          {navigation.slice(0, 6).map((item) => (
            <a
              key={item.id}
              href={`#${item.id}`}
              aria-current={page === item.id ? 'page' : undefined}
              onClick={(e) => {
                e.preventDefault();
                navigate(item.id);
              }}
            >
              <item.icon size={18} />
              <span>{item.label}</span>
              {item.id === 'planner' && (
                <span className="nav-spark">
                  <Sparkles size={12} />
                </span>
              )}
            </a>
          ))}
          <p className="nav-caption mt-7">ROOM FOR YOU</p>
          {navigation.slice(6).map((item) => (
            <a
              key={item.id}
              href={`#${item.id}`}
              aria-current={page === item.id ? 'page' : undefined}
              onClick={(e) => {
                e.preventDefault();
                navigate(item.id);
              }}
            >
              <item.icon size={18} />
              <span>{item.label}</span>
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <Leaf size={18} />
            <p>
              A little more balance.
              <br />
              <span>A little more you.</span>
            </p>
          </div>
          <div className="profile">
            <span className="avatar">{name.slice(0, 1).toUpperCase()}</span>
            <div>
              <strong>{name} Morgan</strong>
              <p>Local demo workspace</p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Open profile settings"
              onClick={() => navigate('settings')}
            >
              <Settings2 size={17} />
            </Button>
          </div>
        </div>
      </aside>
      <div className="app-body">
        <header className="topbar">
          <div className="breadcrumb">
            <span>My workspace</span>
            <ChevronRight size={14} />
            <strong>
              {navigation.find((item) => item.id === page)?.label}
            </strong>
          </div>
          <div className="topbar-actions">
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Switch to ${resolvedAppearance === 'dark' ? 'light' : 'dark'} appearance`}
              onClick={() =>
                setAppearance(resolvedAppearance === 'dark' ? 'light' : 'dark')
              }
            >
              {resolvedAppearance === 'dark' ? (
                <Sun size={18} />
              ) : (
                <Moon size={18} />
              )}
            </Button>
            <span className="header-date">
              {demoDate} <span>· Asia/Kolkata</span>
            </span>
            <div className="mode-switch" aria-label="Workspace mode">
              <button
                aria-pressed={!personal}
                onClick={() => {
                  setPersonal(false);
                  setNotice('Work mode resumed.');
                }}
              >
                <BriefcaseBusiness size={14} />
                <span>Work</span>
              </button>
              <button
                aria-pressed={personal}
                onClick={() => {
                  setPersonal(true);
                  setNotice(
                    'Personal mode. Optional work alerts are suppressed in this demo.',
                  );
                }}
              >
                <Leaf size={14} />
                <span>Personal</span>
              </button>
            </div>
            <span className="avatar small-avatar">{name.slice(0, 1)}</span>
          </div>
        </header>
        <div className="demo-banner">
          <span>
            <span className="demo-dot" /> Interactive prototype{' '}
            <span className="banner-detail">
              · Sample day: Dec 9, 2026 · Demo data resets on refresh
            </span>
          </span>
          <span className="text-xs">
            No external services <ArrowUpRight size={12} className="inline" />
          </span>
        </div>
        <main
          id="main-content"
          className="main-content"
          tabIndex={-1}
          data-page={page}
        >
          {(page === 'today' || page === 'personal') && (
            <Today
              name={name}
              plan={plan}
              notes={notes}
              logs={logs}
              setLogs={setLogs}
              navigate={navigate}
              personal={personal}
              onPersonal={mode}
              target={target}
              serving={serving}
              goal={goal}
              completed={completed.length}
              onAssistant={(text) => {
                setAssistantDraft(text);
                navigate('assistant');
              }}
            />
          )}{' '}
          {page === 'planner' && (
            <Planner plan={plan} onApply={setPlan} announce={setNotice} />
          )}{' '}
          {page === 'routines' && (
            <Routines
              logs={logs}
              setLogs={setLogs}
              target={target}
              serving={serving}
            />
          )}{' '}
          {page === 'journal' && (
            <Journal notes={notes} setNotes={setNotes} announce={setNotice} />
          )}{' '}
          {page === 'assistant' && (
            <Assistant
              initialMessage={assistantDraft}
              onPlanner={() => navigate('planner')}
              onMemory={(text) => {
                setMemories([...memories, text]);
                setNotice('Preference saved locally. Inspect it in Settings.');
              }}
            />
          )}{' '}
          {page === 'growth' && (
            <Growth
              goal={goal}
              setGoal={setGoal}
              completed={completed}
              setCompleted={setCompleted}
            />
          )}{' '}
          {page === 'review' && <Review />}{' '}
          {page === 'settings' && (
            <Settings
              appearance={appearance}
              onAppearance={setAppearance}
              memories={memories}
              setMemories={setMemories}
              target={target}
              serving={serving}
              onHydration={(value, size) => {
                setTarget(value);
                setServing(size);
              }}
              onSignOut={reset}
              announce={setNotice}
            />
          )}
          <footer className="page-footer">
            <span>BeyondCode · Build your career. Live your life.</span>
            <span>Made for a little more balance.</span>
          </footer>
        </main>
      </div>
      <nav className="mobile-nav" aria-label="Mobile navigation">
        {navigation.slice(0, 4).map((item) => (
          <a
            href={`#${item.id}`}
            key={item.id}
            aria-current={page === item.id ? 'page' : undefined}
            onClick={(e) => {
              e.preventDefault();
              navigate(item.id);
            }}
          >
            <item.icon size={20} />
            <span>
              {item.id === 'routines'
                ? 'Routines'
                : item.id === 'journal'
                  ? 'Journal'
                  : item.id === 'assistant'
                    ? 'Assistant'
                    : item.label}
            </span>
          </a>
        ))}
        <Button variant="ghost" onClick={() => setMore(true)}>
          <MoreHorizontal size={21} />
          <span>More</span>
        </Button>
      </nav>
      <ConfirmDialog
        open={more}
        onOpenChange={setMore}
        title="Your workspace"
        description="A little space for every part of your day."
      >
        <div className="more-menu">
          {navigation.slice(4).map((item) => (
            <Button
              key={item.id}
              variant="ghost"
              onClick={() => navigate(item.id)}
            >
              <item.icon size={18} />
              {item.label}
              <ChevronRight size={15} />
            </Button>
          ))}
        </div>
      </ConfirmDialog>
      <div
        role="status"
        aria-live="polite"
        className={notice ? 'toast' : 'sr-only'}
      >
        {notice}
        {notice && (
          <button
            className="ml-4 underline min-h-11"
            onClick={() => setNotice('')}
            aria-label="Dismiss notification"
          >
            Dismiss
          </button>
        )}
      </div>
    </div>
  );
}
