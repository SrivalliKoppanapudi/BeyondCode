export type Page =
  | 'today'
  | 'assistant'
  | 'routines'
  | 'journal'
  | 'planner'
  | 'growth'
  | 'personal'
  | 'review'
  | 'settings';
export interface PlanItem {
  id: string;
  time: string;
  end: string;
  title: string;
  category: 'work' | 'personal' | 'learning';
  fixed?: boolean;
  completed?: boolean;
  reason?: string;
}
export interface Note {
  id: string;
  title: string;
  body: string;
  time: string;
  date: string;
  tags: string[];
  minutes: number | null;
}
export const demoDate = 'Wednesday, December 9';
export const initialPlan: PlanItem[] = [
  {
    id: 'focus',
    time: '09:00',
    end: '11:30',
    title: 'Deep work · API performance',
    category: 'work',
    completed: true,
  },
  {
    id: 'sync',
    time: '11:30',
    end: '12:00',
    title: 'Team stand-up',
    category: 'work',
    fixed: true,
    completed: true,
  },
  {
    id: 'build',
    time: '14:00',
    end: '17:30',
    title: 'Build · Authentication flow',
    category: 'work',
  },
  {
    id: 'walk',
    time: '18:00',
    end: '18:45',
    title: 'Evening walk',
    category: 'personal',
  },
  {
    id: 'dinner',
    time: '19:30',
    end: '20:00',
    title: 'Dinner with family',
    category: 'personal',
    fixed: true,
  },
  {
    id: 'study',
    time: '20:00',
    end: '21:00',
    title: 'System design · Caching',
    category: 'learning',
  },
  {
    id: 'rest',
    time: '22:30',
    end: '23:00',
    title: 'Wind down',
    category: 'personal',
    fixed: true,
  },
];
export const revisedPlan: PlanItem[] = initialPlan
  .map((item) =>
    item.id === 'build'
      ? { ...item, end: '19:00', reason: 'Make room for the urgent release.' }
      : item.id === 'walk'
        ? {
            ...item,
            time: '20:00',
            end: '20:45',
            reason: 'Move your full 45-minute walk after dinner.',
          }
        : item.id === 'study'
          ? {
              ...item,
              time: '20:45',
              end: '21:45',
              reason:
                'Keep the full study hour, with 45 minutes before wind-down.',
            }
          : item,
  )
  .sort((left, right) => left.time.localeCompare(right.time));
export const notes: Note[] = [
  {
    id: 'n1',
    title: 'A faster path to the data',
    body: 'Reduced API latency by adding a composite index. Compared query plans and documented the trade-offs for the team.',
    time: '11:15',
    date: '2026-12-09',
    tags: ['Engineering', 'Performance'],
    minutes: 90,
  },
  {
    id: 'n2',
    title: 'Authentication, one step at a time',
    body: 'Mapped the sign-in edge cases and reviewed the token refresh flow with Maya. Next: add expiry handling.',
    time: '15:20',
    date: '2026-12-09',
    tags: ['Product', 'Collaboration'],
    minutes: null,
  },
  {
    id: 'n3',
    title: 'Notes from system design',
    body: 'Explored cache invalidation and the difference between write-through and cache-aside patterns.',
    time: '20:30',
    date: '2026-12-08',
    tags: ['Learning'],
    minutes: 40,
  },
];
export const milestones = [
  {
    title: 'Strengthen the foundations',
    detail: 'Networking, databases & operating systems',
    items: [
      'HTTP & networking',
      'Database indexing',
      'Concurrency fundamentals',
    ],
  },
  {
    title: 'Design for scale',
    detail: 'Caching, queues & distributed systems',
    items: ['Caching patterns', 'Message queues', 'Design a URL shortener'],
  },
  {
    title: 'Put it into practice',
    detail: 'Build, document & share',
    items: [
      'Architecture case study',
      'Mock design interview',
      'Publish your learnings',
    ],
  },
];
export const milestoneCount = milestones.reduce(
  (total, phase) => total + phase.items.length,
  0,
);
export const resources = [
  {
    title: 'System Design Primer',
    domain: 'github.com',
    url: 'https://github.com/donnemartin/system-design-primer',
    description: 'An open-source guide to designing large-scale systems.',
    tag: 'System design',
  },
  {
    title: 'Learn TypeScript',
    domain: 'typescriptlang.org',
    url: 'https://www.typescriptlang.org/docs/handbook/intro.html',
    description: 'The official handbook, from everyday types to generics.',
    tag: 'TypeScript',
  },
];
export const week = [
  { day: 'Mon', water: 1750, habits: 3 },
  { day: 'Tue', water: 2000, habits: 3 },
  { day: 'Wed', water: 1250, habits: 2 },
  { day: 'Thu', water: null, habits: null },
  { day: 'Fri', water: null, habits: null },
  { day: 'Sat', water: null, habits: null },
  { day: 'Sun', water: null, habits: null },
];
