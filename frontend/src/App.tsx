import { AnimatePresence, motion, MotionConfig } from "framer-motion";
import {
  CalendarCheck, CarFront, ChartColumn, CreditCard, KeyRound, LayoutDashboard, Lightbulb, LogOut, type LucideIcon, Menu, MessageCircle,
  Moon, Search, Settings as Cog, Star, Sun, Tag, Users, Wrench,
} from "lucide-react";
import { Component, createContext, lazy, ReactNode, Suspense, useCallback, useContext, useEffect, useState } from "react";
import { BrowserRouter, Link, Navigate, NavLink, Route, Routes, useLocation, useNavigate, useOutlet } from "react-router-dom";
import { api, session, setUnauthorizedHandler } from "./api";
import { ConfirmProvider, EASE, Logo, Skeleton, ToastProvider, useToast } from "./components/ui";
import { isoDate } from "./format";
import { getTheme, setTheme } from "./theme";
import type { Health, Role, TokenResponse } from "./types";
import Login from "./pages/Login";
import Register from "./pages/Register";

// Each page is its own chunk, so signing in doesn't download the whole admin console.
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Vehicles = lazy(() => import("./pages/Vehicles"));
const Customers = lazy(() => import("./pages/Customers"));
const Rentals = lazy(() => import("./pages/Rentals"));
const Payments = lazy(() => import("./pages/Payments"));
const Maintenance = lazy(() => import("./pages/Maintenance"));
const Reports = lazy(() => import("./pages/Reports"));
const Assistant = lazy(() => import("./pages/Assistant"));
const SmartSearch = lazy(() => import("./pages/SmartSearch"));
const Recommend = lazy(() => import("./pages/Recommend"));
const Pricing = lazy(() => import("./pages/Pricing"));
const Insights = lazy(() => import("./pages/Insights"));
const Settings = lazy(() => import("./pages/Settings"));
const Credits = lazy(() => import("./pages/Credits"));
const BrowseVehicles = lazy(() => import("./pages/Portal").then((m) => ({ default: m.BrowseVehicles })));
const MyBookings = lazy(() => import("./pages/Portal").then((m) => ({ default: m.MyBookings })));

// ---------------------------------------------------------------- app state
interface AppState {
  email: string | null;
  role: Role;
  name: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (body: Record<string, string | null>) => Promise<void>;
  logout: () => void;
  health: Health | null;
  /** Business "today" from the server (IST), falls back to the browser date. */
  today: string;
}
const AppCtx = createContext<AppState>(null!);
export const useApp = () => useContext(AppCtx);

function AppProvider({ children }: { children: ReactNode }) {
  const [email, setEmail] = useState<string | null>(session.token ? session.email : null);
  const [health, setHealth] = useState<Health | null>(null);
  const toast = useToast();

  const logout = useCallback(() => {
    session.clear();
    setEmail(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (session.token || email) toast("error", "Session expired, please sign in again");
      logout();
    });
  }, [logout, toast, email]);

  useEffect(() => {
    api.get<Health>("/health").then(setHealth).catch(() => setHealth(null));
  }, [email]);

  const login = async (e: string, p: string) => {
    const r = await api.post<TokenResponse>("/auth/login", { email: e, password: p });
    session.save(r);
    setEmail(r.email);
  };

  const register = async (body: Record<string, string | null>) => {
    const r = await api.post<TokenResponse>("/auth/register", body);
    session.save(r);
    setEmail(r.email);
  };

  return (
    <AppCtx.Provider value={{ email, role: session.role, name: session.name, login, register, logout, health, today: health?.today ?? isoDate() }}>
      {children}
    </AppCtx.Provider>
  );
}

// ------------------------------------------------------------------- layout
type Nav = { group: string; items: { to: string; label: string; icon: LucideIcon }[] }[];
const CUSTOMER_NAV: Nav = [
  { group: "Rent", items: [
    { to: "/", label: "Book a vehicle", icon: CarFront },
    { to: "/my-bookings", label: "My bookings", icon: CalendarCheck },
  ]},
  { group: "AI tools", items: [
    { to: "/assistant", label: "AI assistant", icon: MessageCircle },
    { to: "/search", label: "Smart search", icon: Search },
    { to: "/recommend", label: "Recommendations", icon: Star },
  ]},
];
const NAV: Nav = [
  { group: "Operations", items: [
    { to: "/", label: "Dashboard", icon: LayoutDashboard },
    { to: "/rentals", label: "Rentals", icon: KeyRound },
    { to: "/vehicles", label: "Vehicles", icon: CarFront },
    { to: "/customers", label: "Customers", icon: Users },
    { to: "/payments", label: "Payments", icon: CreditCard },
    { to: "/maintenance", label: "Maintenance", icon: Wrench },
    { to: "/reports", label: "Reports", icon: ChartColumn },
  ]},
  { group: "AI tools", items: [
    { to: "/ai/assistant", label: "Rental assistant", icon: MessageCircle },
    { to: "/ai/search", label: "Smart search", icon: Search },
    { to: "/ai/recommend", label: "Recommendations", icon: Star },
    { to: "/ai/pricing", label: "Pricing", icon: Tag },
    { to: "/ai/insights", label: "Business insights", icon: Lightbulb },
  ]},
];

function NavItem({ to, label, icon: Icon }: Nav[number]["items"][number]) {
  return (
    <NavLink to={to} end={to === "/"} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
      {({ isActive }) => <>
        {isActive && <motion.span layoutId="nav" className="nav-pill" transition={{ duration: 0.35, ease: EASE }} />}
        <Icon size={19} strokeWidth={1.9} aria-hidden /><span>{label}</span>
      </>}
    </NavLink>
  );
}

function Layout() {
  const { email, name, role, logout, health } = useApp();
  const isAdmin = role === "admin";
  const [open, setOpen] = useState(false);
  const [theme, setT] = useState(getTheme);
  const loc = useLocation();
  const outlet = useOutlet();
  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
  }, [loc.pathname]);
  const flip = () => setT(setTheme(theme === "dark" ? "light" : "dark"));

  return (
    <div className="shell">
      <a className="btn btn-primary skip" href="#content">Skip to content</a>
      <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>
        <div className="brand">
          <Logo />
          <div>
            <div className="brand-name">RIDO</div>
            <div className="brand-sub">{isAdmin ? "Fleet console" : "Vehicle rentals"}</div>
          </div>
        </div>
        <nav aria-label="Main">
          {(isAdmin ? NAV : CUSTOMER_NAV).map((g) => (
            <div key={g.group} className="nav-group">
              <div className="nav-title">{g.group}</div>
              {g.items.map((n) => <NavItem key={n.to} {...n} />)}
            </div>
          ))}
        </nav>
        <div className="sidebar-foot">
          {isAdmin && health && (
            <div className="health">
              <span className={`dot ${health.database === "up" ? "dot-good" : "dot-bad"}`} /> Database {health.database}
              <br />
              <span className={`dot ${health.ai.configured ? "dot-good" : "dot-warn"}`} /> {health.ai.configured ? "Gemini AI online" : "AI rule-based"}
            </div>
          )}
          {isAdmin && <NavItem to="/settings" label="Settings" icon={Cog} />}
          <div className="who">
            <span className="avatar" aria-hidden>{(name || email)?.[0]?.toUpperCase()}</span>
            <span className="who-email" title={email ?? ""}>{name || email}</span>
            <button className="icon-btn" onClick={flip} title={`Switch to ${theme === "dark" ? "light" : "dark"} theme`} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            <button className="icon-btn" onClick={logout} title="Sign out" aria-label="Sign out"><LogOut size={17} /></button>
          </div>
          <Link className="muted small" style={{ padding: "8px 10px 0", display: "block" }} to="/credits">Photo credits</Link>
        </div>
      </aside>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <div className="main">
        <div className="topbar">
          <button className="icon-btn" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <Logo size={28} /><span className="brand-name">RIDO</span>
        </div>
        {health?.database === "down" && (
          <div className="alert alert-error banner">Database is unreachable — data may be stale and changes will fail.</div>
        )}
        <main className="content" id="content">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={loc.pathname} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transitionEnd: { transform: "none" } }}
              exit={{ opacity: 0, transition: { duration: 0.1 } }} transition={{ duration: 0.28, ease: EASE }}>
              <PageBoundary><Suspense fallback={<Skeleton kind="stats" n={4} />}>{outlet}</Suspense></PageBoundary>
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}

/** Keeps a crash in one page from blanking the whole app; resets on navigation (keyed by path). */
class PageBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className="alert alert-error" role="alert">
        <strong>This page hit an error.</strong> {this.state.error.message}
        <button className="btn btn-sm" onClick={() => this.setState({ error: null })}>Try again</button>
      </div>
    );
  }
}

/** Once someone is signed in and the first page is up, fetch the other pages' code so menu clicks open at once. */
function preload(role: Role) {
  const shared = [() => import("./pages/Assistant"), () => import("./pages/SmartSearch"), () => import("./pages/Recommend")];
  const admin = [() => import("./pages/Rentals"), () => import("./pages/Vehicles"), () => import("./pages/Customers"), () => import("./pages/Payments"),
    () => import("./pages/Maintenance"), () => import("./pages/Reports"), () => import("./pages/Pricing"), () => import("./pages/Insights"), () => import("./pages/Settings")];
  return setTimeout(() => { for (const load of role === "admin" ? [...admin, ...shared] : shared) load().catch(() => {}); }, 1500);
}

function RequireAuth() {
  const { email, role } = useApp();
  const loc = useLocation();
  useEffect(() => {
    if (!email) return;
    const t = preload(role);
    return () => clearTimeout(t);
  }, [email, role]);
  if (!email) return <Navigate to="/login" replace state={{ from: loc.pathname }} />;
  return <Layout />;
}

function LoginRoute({ children }: { children: ReactNode }) {
  const { email } = useApp();
  const nav = useNavigate();
  const loc = useLocation();
  useEffect(() => {
    if (email) nav((loc.state as { from?: string } | null)?.from ?? "/", { replace: true });
  }, [email, nav, loc.state]);
  return <>{children}</>;
}

const ADMIN_ROUTES = (
  <>
    <Route index element={<Dashboard />} />
    <Route path="rentals" element={<Rentals />} />
    <Route path="vehicles" element={<Vehicles />} />
    <Route path="customers" element={<Customers />} />
    <Route path="payments" element={<Payments />} />
    <Route path="maintenance" element={<Maintenance />} />
    <Route path="reports" element={<Reports />} />
    <Route path="ai/assistant" element={<Assistant />} />
    <Route path="ai/search" element={<SmartSearch />} />
    <Route path="ai/recommend" element={<Recommend />} />
    <Route path="ai/pricing" element={<Pricing />} />
    <Route path="ai/insights" element={<Insights />} />
    <Route path="settings" element={<Settings />} />
    <Route path="credits" element={<Credits />} />
  </>
);
const CUSTOMER_ROUTES = (
  <>
    <Route index element={<BrowseVehicles />} />
    <Route path="my-bookings" element={<MyBookings />} />
    <Route path="assistant" element={<Assistant portal />} />
    <Route path="search" element={<SmartSearch portal />} />
    <Route path="recommend" element={<Recommend portal />} />
    <Route path="credits" element={<Credits />} />
  </>
);

function AppRoutes() {
  const { role } = useApp();
  return (
    <Routes>
      <Route path="/login" element={<LoginRoute><Login /></LoginRoute>} />
      <Route path="/register" element={<LoginRoute><Register /></LoginRoute>} />
      <Route element={<RequireAuth />}>
        {role === "admin" ? ADMIN_ROUTES : CUSTOMER_ROUTES}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <ToastProvider>
          <ConfirmProvider>
            <AppProvider>
              <AppRoutes />
            </AppProvider>
          </ConfirmProvider>
        </ToastProvider>
      </BrowserRouter>
    </MotionConfig>
  );
}
