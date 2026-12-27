import { useEffect, useState, type FormEvent } from 'react';
import { Button } from './components/ui/button';
import { readAppearance, resolveAppearance } from './lib/appearance';
type Profile = {
  timezone: string;
  work_days: number[];
  work_start: string;
  work_end: string;
  bedtime: string;
  interests: string[];
  preferences_version: number;
  reminders_enabled: boolean;
  memory_retrieval_enabled: boolean;
  journal_indexing_enabled: boolean;
  ai_consent_at: string | null;
};
type RecordId = { id: string; version: number };
type Slot = {
  id: string;
  category: 'personal' | 'work';
  title: string;
  starts_at: string;
  ends_at: string;
  fixed: boolean;
};
type Proposal = {
  proposal_id: string;
  plan_version: number;
  before_snapshot: Slot[];
  after_snapshot: Slot[];
  reasons: string[];
};
type Today = {
  date: string;
  mode: 'work' | 'personal';
  plan: { version: number; items: Slot[] };
  habit_progress: {
    habit_id: string;
    title: string;
    kind: string;
    logged_ml: number;
    target_ml: number;
    remaining_ml: number;
    completed: boolean;
  }[];
  work_notes: (RecordId & { body: string })[];
  upcoming_reminders: (RecordId & { due_at: string; definition_id: string })[];
  delivery_status: { limitations: string[] };
};
type Data = {
  me: Profile;
  today: Today;
  memories: (RecordId & { content: string })[];
  reminders: (RecordId & { title: string })[];
};
const field = (data: FormData, key: string) =>
  String(data.get(key) ?? '').trim();
const values = (e: FormEvent<HTMLFormElement>) => {
  e.preventDefault();
  return new FormData(e.currentTarget);
};
type Match = {
  source_id: string;
  excerpt: string;
  local_date?: string;
  url?: string;
  title?: string;
};
type Answer =
  | { status: 'plan'; plan: Proposal }
  | { status: 'answer'; items: Match[] }
  | {
      status:
        'needs_clarification' | 'habit' | 'journal' | 'memory' | 'reminder';
      text: string;
      action_id?: string;
      habit_id?: string;
    };
const pages = [
  'Today',
  'Assistant',
  'Planner',
  'Routines',
  'Journal',
  'Memory',
  'Settings',
];
function client(token: string) {
  return async function request<T>(
    path: string,
    body?: unknown,
    method = body ? 'POST' : 'GET',
  ): Promise<T> {
    const origin =
      location.origin === 'http://127.0.0.1:8017'
        ? ''
        : (import.meta.env.VITE_API_URL ?? '');
    if (
      origin &&
      !/^https:\/\/[^/]+$|^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(
        origin,
      )
    )
      throw Error('Invalid API configuration.');
    const r = await fetch(origin + '/api/v1' + path, {
      method,
      headers: {
        Authorization: 'Bearer ' + token,
        'Content-Type': 'application/json',
        ...(method === 'POST'
          ? { 'Idempotency-Key': crypto.randomUUID() }
          : {}),
      },
      body: JSON.stringify(body),
    });
    if (r.status === 204) return undefined as T;
    const data = await r.json();
    if (!r.ok)
      throw new Error(
        r.status === 404 && path === '/me' && method === 'GET'
          ? 'onboard'
          : (data.error?.message ?? 'Request failed'),
      );
    return data;
  };
}
async function load(token: string): Promise<Data> {
  const api = client(token);
  const me = await api<Profile>('/me');
  const [today, memory, alerts] = await Promise.all([
    api<Today>('/today'),
    api<{ items: Data['memories'] }>('/memories'),
    api<{ items: Data['reminders'] }>('/reminders?active=true&limit=100'),
  ]);
  return { me, today, memories: memory.items, reminders: alerts.items };
}
export function Connected({
  token,
  logout,
}: {
  token: string;
  logout: () => void;
}) {
  const [data, set] = useState<Data>();
  const [page, go] = useState('Today');
  const [message, say] = useState('Loading your day…');
  const [busy, lock] = useState(false);
  const [plan, preview] = useState<Proposal>();
  const [undo, last] = useState<RecordId>();
  const [summary, show] = useState('');
  const [matches, results] = useState<Match[]>();
  const [pending, clarify] = useState('');
  const [appearance, theme] = useState(
    readAppearance(localStorage.getItem('bc-theme')),
  );
  const api = client(token);
  useEffect(() => {
    let active = true;
    load(token)
      .then((d) => {
        if (active) {
          set(d);
          say('');
        }
      })
      .catch((e) => {
        if (active) {
          if (e.message === 'onboard') {
            go('Settings');
            say('Set up your day');
          } else say('Could not load your day. Retry or sign in again.');
        }
      });
    return () => {
      active = false;
    };
  }, [token]);
  async function run(action: () => Promise<unknown>, success = 'Saved') {
    if (busy) return;
    lock(true);
    results(undefined);
    say('Working…');
    try {
      await action();
      say(success);
      try {
        set(await load(token));
      } catch {
        say(success + ' · Refresh to reload your data.');
      }
    } catch (e) {
      say(
        e instanceof Error
          ? e.message
          : 'Request failed. Refresh before trying again.',
      );
    } finally {
      lock(false);
    }
  }
  const me = data?.me,
    t = data?.today;
  const local = Intl.DateTimeFormat().resolvedOptions().timeZone;
  const time = (v: string) =>
    new Date(v).toLocaleTimeString('en-GB', {
      timeZone: me?.timezone,
      hour: '2-digit',
      minute: '2-digit',
    });
  const at = (v: string) => {
    if (
      me?.timezone !== local &&
      !(me?.timezone === 'UTC' && local === 'Etc/UTC')
    )
      throw Error(
        'Match your device timezone to your profile before scheduling.',
      );
    return new Date(t?.date + 'T' + v).toISOString();
  };
  const remove = (path: string, item: RecordId) =>
    run(
      () =>
        api(
          path + '/' + item.id + '?expected_version=' + item.version,
          undefined,
          'DELETE',
        ),
      'Removed',
    );
  function settings(e: FormEvent<HTMLFormElement>) {
    const f = values(e);
    const changes = {
      timezone: field(f, 'timezone'),
      work_start: field(f, 'work_start'),
      work_end: field(f, 'work_end'),
      work_days: f.getAll('day').map(Number),
      bedtime: field(f, 'bedtime'),
      interests: field(f, 'interests')
        .split(',')
        .map((x) => x.trim())
        .filter(Boolean),
      reminders_enabled: f.has('reminders'),
      memory_retrieval_enabled: f.has('memory'),
      memory_consent: f.has('memory'),
      journal_indexing_enabled: f.has('index'),
      indexing_consent: f.has('index'),
      ai_consent: f.has('external'),
    };
    run(async () => {
      if (!me) {
        await api('/onboarding', changes);
        go('Today');
        return;
      }
      const body = { changes, expected_version: me.preferences_version };
      const result = await api<{
        preview_id: string;
        affected_occurrences: unknown[];
      }>('/settings/previews', body);
      if (
        !confirm(
          'Apply preferences? Affected reminders: ' +
            result.affected_occurrences.length,
        )
      )
        throw Error('Cancelled');
      await api('/me', { ...body, preview_id: result.preview_id }, 'PATCH');
    });
  }
  return (
    <main
      data-theme={t?.mode}
      data-appearance={resolveAppearance(
        appearance,
        window.matchMedia('(prefers-color-scheme: dark)').matches,
      )}
      className="min-h-screen bg-[var(--canvas)] text-[var(--ink)]"
    >
      <div className="mx-auto grid max-w-5xl gap-5 p-4 sm:p-8">
        <header className="flex flex-wrap items-center gap-3">
          <h1 className="mr-auto">BeyondCode</h1>
          <select
            aria-label="Appearance"
            value={appearance}
            onChange={(e) => {
              theme(readAppearance(e.target.value));
              localStorage.setItem('bc-theme', e.target.value);
            }}
          >
            {['system', 'light', 'dark'].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
          <Button onClick={logout}>Sign out</Button>
        </header>
        {data && (
          <nav className="flex flex-wrap gap-2">
            {pages.map((x) => (
              <Button
                key={x}
                variant={x === page ? 'default' : 'outline'}
                onClick={() => {
                  results(undefined);
                  go(x);
                }}
              >
                {x}
              </Button>
            ))}
          </nav>
        )}
        <div role="status">{message}</div>
        <fieldset
          disabled={busy}
          className="grid min-w-0 gap-4 [&_form]:flex [&_form]:flex-wrap [&_form]:gap-3 [&_label]:grid [&_label]:gap-1 [&_input]:max-w-full [&_p]:break-words"
        >
          {page === 'Settings' && (
            <section className="card grid gap-4">
              <h2>Preferences</h2>
              <form onSubmit={settings}>
                <label>
                  Timezone
                  <input
                    name="timezone"
                    defaultValue={me?.timezone ?? local}
                    required
                  />
                </label>
                {(['work_start', 'work_end', 'bedtime'] as const).map(
                  (k, i) => (
                    <label key={k}>
                      {['Work starts', 'Work ends', 'Bedtime'][i]}
                      <input
                        required
                        type="time"
                        name={k}
                        defaultValue={me?.[k] ?? ['09:00', '18:00', '23:00'][i]}
                      />
                    </label>
                  ),
                )}
                <div className="flex w-full flex-wrap gap-4">
                  {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(
                    (d, i) => (
                      <label key={d}>
                        {d}
                        <input
                          type="checkbox"
                          name="day"
                          value={i}
                          defaultChecked={me ? me.work_days.includes(i) : i < 5}
                        />
                      </label>
                    ),
                  )}
                </div>
                <label>
                  Interests, comma separated
                  <input
                    name="interests"
                    defaultValue={me?.interests.join(', ')}
                  />
                </label>
                <label>
                  Enable reminders
                  <input
                    type="checkbox"
                    name="reminders"
                    defaultChecked={me?.reminders_enabled}
                  />
                </label>
                <label>
                  Allow memory storage and retrieval
                  <input
                    type="checkbox"
                    name="memory"
                    defaultChecked={me?.memory_retrieval_enabled}
                  />
                </label>
                <label>
                  Index journal locally
                  <input
                    type="checkbox"
                    name="index"
                    defaultChecked={me?.journal_indexing_enabled}
                  />
                </label>
                <label>
                  Send assistant messages, including any work notes typed there,
                  to Groq for external processing. Avoid confidential details.
                  <input
                    type="checkbox"
                    name="external"
                    defaultChecked={!!me?.ai_consent_at}
                  />
                </label>
                <Button>Save preferences</Button>
              </form>
              {me && location.port !== '8017' && (
                <div className="flex flex-wrap gap-3">
                  <Button
                    onClick={() =>
                      run(async () => {
                        const link = await api<{ link_url: string }>(
                          '/telegram/link-tokens',
                          {},
                        );
                        if (confirm('Open your private Telegram bot chat?'))
                          window.open(
                            link.link_url,
                            '_blank',
                            'noopener,noreferrer',
                          );
                      }, 'Link created. Start the bot to connect.')
                    }
                  >
                    Connect Telegram
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() =>
                      run(
                        () => api('/telegram/connection', undefined, 'DELETE'),
                        'Disconnected',
                      )
                    }
                  >
                    Disconnect Telegram
                  </Button>
                </div>
              )}
            </section>
          )}

          {t && me && data && (
            <>
              {page === 'Assistant' && (
                <section className="card grid gap-3">
                  <h2>Assistant</h2>
                  <p>
                    Messages go to Groq. Keep confidential information out.
                    Saved notes and memories stay local to this service.
                  </p>
                  {!me.ai_consent_at ? (
                    <p>
                      Enable external processing in Settings to send messages.
                    </p>
                  ) : (
                    <form
                      onSubmit={(e) => {
                        const input = field(values(e), 'message');
                        run(async () => {
                          const answer = await api<Answer>(
                            '/assistant/messages',
                            {
                              message: pending || input,
                              clarification: pending ? input : '',
                            },
                          );
                          clarify('');
                          if (answer.status === 'needs_clarification') {
                            clarify(
                              (pending + ' ' + input).trim().slice(0, 1000),
                            );
                            throw Error(answer.text);
                          }
                          if (answer.status === 'plan') {
                            preview(answer.plan);
                            go('Planner');
                            return;
                          }
                          if (answer.status === 'answer') {
                            results(answer.items);
                            return;
                          }
                          if (
                            !confirm(
                              'Confirm ' + answer.status + ' · ' + answer.text,
                            )
                          )
                            throw Error('Cancelled');
                          if (answer.status === 'reminder')
                            await api('/reminders', {
                              action_id: answer.action_id,
                            });
                          if (answer.status === 'habit')
                            await api('/habit-logs', {
                              habit_id: answer.habit_id,
                              occurred_at: new Date().toISOString(),
                            });
                          if (answer.status === 'memory')
                            await api('/memories', {
                              content: answer.text,
                              confirmed: true,
                            });
                          if (answer.status === 'journal')
                            await api('/work-notes', {
                              body: answer.text,
                              occurred_at: new Date().toISOString(),
                            });
                        }, 'Request processed');
                      }}
                    >
                      <label>
                        {pending ? 'Clarification' : 'Message'}
                        <textarea
                          key={pending}
                          name="message"
                          maxLength={pending ? 500 : 1000}
                          required
                        />
                      </label>
                      <Button>Send</Button>
                      {pending && (
                        <Button type="button" onClick={() => clarify('')}>
                          Start over
                        </Button>
                      )}
                    </form>
                  )}
                </section>
              )}
              {['Assistant', 'Journal', 'Memory'].includes(page) && (
                <section className="card grid gap-3">
                  <h2>Local search</h2>
                  <form
                    onSubmit={(e) => {
                      const query = field(values(e), 'query');
                      run(
                        async () =>
                          results(
                            (
                              await api<{ items: Match[] }>(
                                '/' +
                                  (page === 'Journal'
                                    ? 'journal'
                                    : page === 'Memory'
                                      ? 'memories'
                                      : 'resources') +
                                  '/search',
                                { query },
                              )
                            ).items,
                          ),
                        'Search complete',
                      );
                    }}
                  >
                    <label>
                      {page === 'Assistant'
                        ? 'Find free resources'
                        : page === 'Memory'
                          ? 'Recall memories'
                          : 'Find work notes'}
                      <input name="query" required maxLength={500} />
                    </label>
                    <Button>Search</Button>
                  </form>
                  {matches?.length === 0 && <p>No matching sources.</p>}
                  {matches?.map((m) => (
                    <article key={m.source_id}>
                      {m.url ? (
                        <a
                          className="underline"
                          href={m.url}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {m.title}
                        </a>
                      ) : (
                        m.local_date
                      )}
                      <p>{m.excerpt}</p>
                    </article>
                  ))}
                </section>
              )}
              {page === 'Today' && (
                <section className="card flex flex-wrap items-center gap-4">
                  <div className="mr-auto">
                    <h2>
                      {t.date} · {me.timezone}
                    </h2>
                    <p>
                      {t.mode === 'personal'
                        ? me.interests[0]
                          ? 'Optional · ' + me.interests[0]
                          : 'Personal time'
                        : 'Work mode'}
                    </p>
                  </div>
                  <Button
                    onClick={() =>
                      run(() =>
                        api('/mode', {
                          mode: t.mode === 'personal' ? 'work' : 'personal',
                          expected_version: me.preferences_version,
                        }),
                      )
                    }
                  >
                    {t.mode === 'personal' ? 'Resume work' : 'Clock out'}
                  </Button>
                </section>
              )}
              {(page === 'Today' || page === 'Planner') && (
                <section className="card grid gap-4">
                  <h2>Today's schedule</h2>
                  {!t.plan.items.length && <p>Nothing scheduled yet.</p>}
                  {t.plan.items.map((i) => (
                    <p key={i.starts_at}>
                      {time(i.starts_at)} – {time(i.ends_at)} · {i.title}{' '}
                      {i.fixed && ' · Fixed'}
                      {page === 'Planner' && (
                        <Button
                          variant="ghost"
                          onClick={() =>
                            run(async () => {
                              const draft = await api<{ action_id: string }>(
                                '/reminder-previews',
                                {
                                  reminders: [
                                    {
                                      title: i.title,
                                      category: i.category,
                                      plan_item_id: i.id,
                                      recurrence: {
                                        kind: 'once',
                                        at: i.starts_at,
                                      },
                                    },
                                  ],
                                },
                              );
                              if (
                                !confirm(
                                  'Remind me at ' +
                                    time(i.starts_at) +
                                    ' for ' +
                                    i.title +
                                    '?',
                                )
                              )
                                throw Error('Cancelled');
                              await api('/reminders', {
                                action_id: draft.action_id,
                              });
                            }, 'Reminder linked')
                          }
                        >
                          Link reminder
                        </Button>
                      )}
                    </p>
                  ))}
                  {page === 'Planner' && (
                    <>
                      <form
                        onSubmit={(e) => {
                          const f = values(e);
                          run(() =>
                            api('/plans/' + t.date + '/items', {
                              expected_plan_version: t.plan.version,
                              item: {
                                title: field(f, 'title'),
                                category: 'personal',
                                fixed: f.has('fixed'),
                                starts_at: at(field(f, 'start')),
                                ends_at: at(field(f, 'end')),
                              },
                            }),
                          );
                        }}
                      >
                        <label>
                          Activity
                          <input name="title" required />
                        </label>
                        <label>
                          Start
                          <input type="time" name="start" required />
                        </label>
                        <label>
                          End
                          <input type="time" name="end" required />
                        </label>
                        <label>
                          Fixed
                          <input type="checkbox" name="fixed" />
                        </label>
                        <Button>Add activity</Button>
                      </form>
                      <h2>Unexpected work?</h2>
                      <form
                        onSubmit={(e) => {
                          const f = values(e);
                          preview(undefined);
                          run(
                            async () =>
                              preview(
                                await api<Proposal>(
                                  '/plans/' + t.date + '/proposals',
                                  {
                                    expected_plan_version: t.plan.version,
                                    busy_until: at(field(f, 'until')),
                                  },
                                ),
                              ),
                            'Review before applying',
                          );
                        }}
                      >
                        <label>
                          Busy until
                          <input type="time" name="until" required />
                        </label>
                        <Button>Preview changes</Button>
                      </form>
                      {plan && (
                        <div className="grid gap-3 rounded-xl bg-muted p-4">
                          {plan.before_snapshot.map((i, n) => {
                            const next = plan.after_snapshot[n];
                            if (!next)
                              return (
                                <p key={i.starts_at}>Missing proposed time</p>
                              );
                            return (
                              <p key={i.starts_at}>
                                {i.title} · {time(i.starts_at)}–
                                {time(i.ends_at)} → {time(next.starts_at)}–
                                {time(next.ends_at)} · {plan.reasons[n]}
                              </p>
                            );
                          })}
                          {['Approve', 'Reject'].map((label) => (
                            <Button
                              key={label}
                              onClick={() =>
                                run(
                                  async () => {
                                    await api(
                                      '/plan-proposals/' +
                                        plan.proposal_id +
                                        '/decisions',
                                      {
                                        decision: label.toLowerCase(),
                                        expected_plan_version:
                                          plan.plan_version,
                                      },
                                    );
                                    preview(undefined);
                                  },
                                  label === 'Approve'
                                    ? 'Plan approved'
                                    : 'Plan rejected',
                                )
                              }
                            >
                              {label}
                            </Button>
                          ))}
                        </div>
                      )}
                    </>
                  )}
                </section>
              )}
              {(page === 'Today' || page === 'Routines') && (
                <>
                  <section className="card grid gap-3">
                    <h2>Habits & hydration</h2>
                    {!t.habit_progress.length && (
                      <p>Add your first habit in Routines.</p>
                    )}
                    {t.habit_progress.map((h) => (
                      <div
                        key={h.habit_id}
                        className="flex flex-wrap items-center gap-2"
                      >
                        <p className="mr-auto">
                          {h.title} ·{' '}
                          {h.kind === 'hydration'
                            ? h.logged_ml +
                              ' / ' +
                              h.target_ml +
                              ' ml · ' +
                              h.remaining_ml +
                              ' ml remaining'
                            : h.completed
                              ? 'Done'
                              : 'Open'}
                        </p>
                        <Button
                          disabled={h.completed && h.kind === 'daily'}
                          onClick={() =>
                            run(async () =>
                              last(
                                (
                                  await api<{ log: RecordId }>('/habit-logs', {
                                    habit_id: h.habit_id,
                                    occurred_at: new Date().toISOString(),
                                  })
                                ).log,
                              ),
                            )
                          }
                        >
                          {h.kind === 'daily' ? 'Mark done' : 'Log serving'}
                        </Button>
                      </div>
                    ))}
                    {undo && (
                      <Button
                        variant="outline"
                        onClick={() =>
                          run(async () => {
                            await api(
                              '/habit-logs/' +
                                undo.id +
                                '?expected_version=' +
                                undo.version,
                              undefined,
                              'DELETE',
                            );
                            last(undefined);
                          }, 'Log undone')
                        }
                      >
                        Undo last log
                      </Button>
                    )}
                    {page === 'Routines' && (
                      <form
                        onSubmit={(e) => {
                          const f = values(e);
                          const water = !!field(f, 'target');
                          run(() =>
                            api('/habits', {
                              title: field(f, 'title'),
                              kind: water ? 'hydration' : 'daily',
                              ...(water
                                ? {
                                    target_ml: Number(field(f, 'target')),
                                    serving_ml: Number(field(f, 'serving')),
                                  }
                                : {}),
                            }),
                          );
                        }}
                      >
                        <label>
                          Habit
                          <input required name="title" />
                        </label>
                        <label>
                          Water target (optional ml)
                          <input type="number" name="target" min="1" />
                        </label>
                        <label>
                          Serving (ml)
                          <input type="number" name="serving" min="1" />
                        </label>
                        <Button>Add habit</Button>
                      </form>
                    )}
                  </section>
                  <section className="card grid gap-3">
                    <h2>Upcoming reminders</h2>
                    <p>
                      {t.delivery_status.limitations
                        .join(' · ')
                        .replaceAll('_', ' ')}
                    </p>
                    {!t.upcoming_reminders.length && <p>No upcoming alerts.</p>}
                    {t.upcoming_reminders.map((o) => (
                      <div key={o.id} className="flex flex-wrap gap-2">
                        <p className="mr-auto">
                          {
                            data.reminders.find((r) => r.id === o.definition_id)
                              ?.title
                          }{' '}
                          ·{' '}
                          {new Date(o.due_at).toLocaleString(undefined, {
                            timeZone: me.timezone,
                          })}
                        </p>
                        <Button
                          variant="outline"
                          onClick={() =>
                            run(async () => {
                              const path = '/occurrences/' + o.id;
                              const change = {
                                expected_version: o.version,
                                snooze_until: new Date(
                                  Math.max(Date.now(), Date.parse(o.due_at)) +
                                    600000,
                                ).toISOString(),
                              };
                              const { due_at } = await api<{ due_at: string }>(
                                path + '/snooze-preview',
                                change,
                              );
                              if (
                                !confirm(
                                  'Snooze until ' +
                                    new Date(due_at).toLocaleString() +
                                    '?',
                                )
                              )
                                throw Error('Cancelled');
                              await api(path + '/actions', {
                                ...change,
                                action: 'snooze',
                                preview_due_at: due_at,
                              });
                            })
                          }
                        >
                          Snooze 10 min
                        </Button>
                        {['complete', 'dismiss'].map((action) => (
                          <Button
                            key={action}
                            onClick={() =>
                              run(() =>
                                api('/occurrences/' + o.id + '/actions', {
                                  expected_version: o.version,
                                  action,
                                }),
                              )
                            }
                          >
                            {action}
                          </Button>
                        ))}
                      </div>
                    ))}
                    {page === 'Routines' && (
                      <>
                        <form
                          onSubmit={(e) => {
                            const f = values(e);
                            run(async () => {
                              const title = field(f, 'title'),
                                clock = field(f, 'clock'),
                                daily = f.has('daily');
                              const res = await api<{ action_id: string }>(
                                '/reminder-previews',
                                {
                                  reminders: [
                                    {
                                      title,
                                      category: field(f, 'category'),
                                      recurrence: daily
                                        ? {
                                            kind: 'daily',
                                            local_time: clock,
                                            timezone: me.timezone,
                                            starts_on: t.date,
                                          }
                                        : { kind: 'once', at: at(clock) },
                                    },
                                  ],
                                },
                              );
                              if (
                                !confirm(
                                  title +
                                    ' · ' +
                                    (daily ? 'Daily' : 'Today') +
                                    ' ' +
                                    clock +
                                    ' ' +
                                    me.timezone,
                                )
                              )
                                throw Error('Cancelled');
                              await api('/reminders', {
                                action_id: res.action_id,
                              });
                            });
                          }}
                        >
                          <label>
                            Reminder
                            <input required name="title" />
                          </label>
                          <label>
                            Time
                            <input type="time" required name="clock" />
                          </label>
                          <label>
                            Daily
                            <input type="checkbox" name="daily" />
                          </label>
                          <select name="category" aria-label="Category">
                            <option>personal</option>
                            <option>work</option>
                          </select>
                          <Button>Preview reminder</Button>
                        </form>
                        {data.reminders.map((r) => (
                          <Button
                            variant="outline"
                            key={r.id}
                            onClick={() => remove('/reminders', r)}
                          >
                            Cancel {r.title}
                          </Button>
                        ))}
                      </>
                    )}
                  </section>
                </>
              )}
              {(page === 'Today' || page === 'Journal') && (
                <section className="card grid gap-3">
                  <h2>Work journal</h2>
                  <form
                    onSubmit={(e) => {
                      const f = values(e);
                      show('');
                      run(() =>
                        api('/work-notes', {
                          body: field(f, 'body'),
                          occurred_at: new Date().toISOString(),
                          duration_minutes: Number(field(f, 'minutes')) || null,
                        }),
                      );
                    }}
                  >
                    <label>
                      Work note
                      <textarea name="body" required />
                    </label>
                    <label>
                      Minutes (optional)
                      <input type="number" name="minutes" min="1" />
                    </label>
                    <Button>Save note</Button>
                  </form>
                  {t.work_notes.map((n) => (
                    <div key={n.id}>
                      <p>{n.body}</p>
                      <Button
                        variant="ghost"
                        onClick={() => {
                          const body = prompt('Edit note', n.body);
                          if (body) {
                            show('');
                            run(() =>
                              api(
                                '/work-notes/' + n.id,
                                { expected_version: n.version, body },
                                'PATCH',
                              ),
                            );
                          }
                        }}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        onClick={() => {
                          show('');
                          remove('/work-notes', n);
                        }}
                      >
                        Delete
                      </Button>
                    </div>
                  ))}
                  {page === 'Journal' && (
                    <>
                      <form
                        onSubmit={(e) => {
                          const f = values(e);
                          run(
                            async () =>
                              show(
                                (
                                  await api<{ text: string }>(
                                    '/journal/summaries',
                                    { from: field(f, 'from'), to: t.date },
                                  )
                                ).text || 'No records',
                              ),
                            'Summary ready',
                          );
                        }}
                      >
                        <label>
                          From (up to seven days)
                          <input
                            name="from"
                            type="date"
                            defaultValue={t.date}
                            required
                          />
                        </label>
                        <Button>Summarize through today</Button>
                      </form>
                      {summary && (
                        <>
                          <p className="whitespace-pre-wrap">{summary}</p>
                          <Button
                            onClick={() =>
                              run(
                                () => navigator.clipboard.writeText(summary),
                                'Copied',
                              )
                            }
                          >
                            Copy
                          </Button>
                        </>
                      )}
                    </>
                  )}
                </section>
              )}
              {page === 'Memory' && (
                <section className="card grid gap-3">
                  <h2>Explicit memories</h2>
                  <p>Stored privately. Memories never approve actions.</p>
                  <form
                    onSubmit={(e) => {
                      const content = field(values(e), 'memory');
                      if (confirm('Remember “' + content + '”?'))
                        run(() =>
                          api('/memories', { confirmed: true, content }),
                        );
                    }}
                  >
                    <label>
                      Memory
                      <input name="memory" required />
                    </label>
                    <Button>Review memory</Button>
                  </form>
                  {data.memories.map((m) => (
                    <div key={m.id}>
                      <p>{m.content}</p>
                      <Button
                        variant="outline"
                        onClick={() => {
                          const content = prompt('Edit memory', m.content);
                          if (
                            content &&
                            confirm('Save this memory? ' + content)
                          )
                            run(() =>
                              api(
                                '/memories/' + m.id,
                                {
                                  content,
                                  expected_version: m.version,
                                  confirmed: true,
                                },
                                'PATCH',
                              ),
                            );
                        }}
                      >
                        Edit memory
                      </Button>
                      <Button onClick={() => remove('/memories', m)}>
                        Forget
                      </Button>
                    </div>
                  ))}
                </section>
              )}
            </>
          )}
        </fieldset>
      </div>
    </main>
  );
}
