import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { Sandbox } from './Sandbox';
import { Auth } from './Auth';
import { createClient } from '@supabase/supabase-js';
import { ErrorBoundary } from './components/ErrorBoundary';
import './styles.css';
const root = document.getElementById('root');
const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
const sandbox = location.origin === 'http://127.0.0.1:8017';
const prototypeTest = import.meta.env.MODE === 'e2e';
const configured =
  !prototypeTest &&
  !sandbox &&
  url?.startsWith('https://') &&
  key?.startsWith('sb_publishable_')
    ? createClient(url, key, { auth: { detectSessionInUrl: false } })
    : null;
if (root)
  ReactDOM.createRoot(root).render(
    <React.StrictMode>
      <ErrorBoundary onReset={() => window.location.reload()}>
        {sandbox ? (
          <Sandbox />
        ) : configured ? (
          <Auth client={configured} />
        ) : prototypeTest || (import.meta.env.DEV && !key && !url) ? (
          <App />
        ) : (
          <p>Configure Supabase to sign in.</p>
        )}
      </ErrorBoundary>
    </React.StrictMode>,
  );
