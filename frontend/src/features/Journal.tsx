import { useState } from 'react';
import { Search, Plus, FileText, Pencil, Trash2, Copy } from 'lucide-react';
import { Card, Heading, Badge, Empty } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { ConfirmDialog } from '@/components/ui/dialog';
import { searchNotes } from '@/lib/model';
import type { Note } from '@/lib/mock-data';
export function Journal({
  notes,
  setNotes,
  announce,
}: {
  notes: Note[];
  setNotes: (notes: Note[]) => void;
  announce: (text: string) => void;
}) {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('');
  const [editor, setEditor] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [minutes, setMinutes] = useState('');
  const [error, setError] = useState('');
  const [deleting, setDeleting] = useState<string | null>(null);
  const [summary, setSummary] = useState(false);
  const [unavailable, setUnavailable] = useState(false);
  const matches = searchNotes(notes, query).filter(
    (note) => !filter || note.date === filter,
  );
  const openEditor = (note?: Note) => {
    setEditing(note?.id ?? null);
    setTitle(note?.title ?? '');
    setBody(note?.body ?? '');
    setMinutes(note?.minutes?.toString() ?? '');
    setError('');
    setEditor(true);
  };
  const save = () => {
    if (!title.trim() || !body.trim()) {
      setError('Add a title and a work note before saving.');
      return;
    }
    const note: Note = {
      id: editing ?? crypto.randomUUID(),
      title: title.trim(),
      body: body.trim(),
      time: '16:30',
      date: '2026-12-09',
      tags: ['Work'],
      minutes: minutes ? Number(minutes) : null,
    };
    setNotes(
      editing
        ? notes.map((old) => (old.id === editing ? note : old))
        : [note, ...notes],
    );
    setEditor(false);
    announce('Note saved locally. Search uses mock text matching.');
  };
  return (
    <>
      <Heading
        eyebrow="THE WORK BEHIND THE WORK"
        title="Your progress, in your words."
        description="Capture the details now. See how far you’ve come later."
        action={
          <Button onClick={() => openEditor()}>
            <Plus size={17} /> Add note
          </Button>
        }
      />
      <Card>
        <div className="search-row">
          <Search size={20} />
          <label className="sr-only" htmlFor="journal-search">
            Search journal
          </label>
          <input
            id="journal-search"
            placeholder="Find a thought, a breakthrough, a lesson…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <label className="sr-only" htmlFor="journal-date">
            Filter by date
          </label>
          <input
            id="journal-date"
            type="date"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
        </div>
        <div className="flex justify-between items-center flex-wrap gap-2 mt-3">
          <p className="text-xs text-secondary">
            Semantic search preview · demo text matching only; no embeddings.
          </p>
          <Button variant="ghost" onClick={() => setUnavailable(!unavailable)}>
            {unavailable
              ? 'Restore search preview'
              : 'Preview unavailable state'}
          </Button>
        </div>
        {unavailable && (
          <div role="alert" className="notice warning">
            Search is unavailable in this simulated state. Browse notes by date
            instead.
          </div>
        )}
      </Card>
      <div className="section-title mt-8">
        <h2>
          {query ? 'Matching notes' : 'Recent entries'}{' '}
          <span className="text-secondary font-normal text-sm">
            ({matches.length})
          </span>
        </h2>
        <Button
          variant="outline"
          disabled={!matches.length}
          onClick={() => setSummary(true)}
        >
          <FileText size={16} /> Preview summary
        </Button>
      </div>
      {!matches.length ? (
        <Card>
          <Empty
            title="No matching notes found."
            description="Try another phrase or date, or capture a new note."
          />
        </Card>
      ) : (
        matches.map((note) => (
          <Card key={note.id} className="note-card">
            <div className="flex justify-between gap-3">
              <div>
                <p className="eyebrow">
                  {note.date} · {note.time} IST
                </p>
                <h2 className="mt-2">{note.title}</h2>
              </div>
              <div className="flex">
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Edit ${note.title}`}
                  onClick={() => openEditor(note)}
                >
                  <Pencil size={16} />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Delete ${note.title}`}
                  onClick={() => setDeleting(note.id)}
                >
                  <Trash2 size={16} />
                </Button>
              </div>
            </div>
            <p className="text-secondary mt-3 leading-relaxed">{note.body}</p>
            <div className="flex gap-2 flex-wrap mt-4">
              {note.tags.map((tag) => (
                <Badge key={tag}>{tag}</Badge>
              ))}
              <Badge tone="green">Source note · demo</Badge>
              {note.minutes !== null && (
                <Badge>{note.minutes} min explicitly logged</Badge>
              )}
            </div>
          </Card>
        ))
      )}
      <ConfirmDialog
        open={editor}
        onOpenChange={setEditor}
        title={editing ? 'Edit work note' : 'Capture a work note'}
        description="Keep it factual. Please use sample content in this local prototype."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            save();
          }}
          className="form-stack"
        >
          <label>
            Title
            <input
              data-dialog-initial-focus
              maxLength={200}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </label>
          <label>
            Work note
            <textarea
              maxLength={4000}
              rows={4}
              value={body}
              onChange={(e) => setBody(e.target.value)}
            />
          </label>
          <label>
            Minutes worked (optional)
            <input
              type="number"
              min="1"
              max="1440"
              value={minutes}
              onChange={(e) => setMinutes(e.target.value)}
            />
          </label>
          {error && (
            <p role="alert" className="text-danger">
              {error}
            </p>
          )}
          <Button type="submit">Save local note</Button>
        </form>
      </ConfirmDialog>
      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={() => setDeleting(null)}
        title="Delete this note?"
        description="It will be removed from local notes and demo search results. This cannot be undone."
      >
        <div className="flex justify-end gap-3">
          <Button
            variant="outline"
            data-dialog-initial-focus
            onClick={() => setDeleting(null)}
          >
            Cancel
          </Button>
          <Button
            variant="destructive"
            onClick={() => {
              setNotes(notes.filter((note) => note.id !== deleting));
              setDeleting(null);
              announce('Local note deleted.');
            }}
          >
            Delete note
          </Button>
        </div>
      </ConfirmDialog>
      <ConfirmDialog
        open={summary}
        onOpenChange={setSummary}
        title="A factual snapshot"
        description="Local excerpt compilation from the currently visible source notes. No AI generation."
      >
        <ul className="summary-list">
          {matches.map((note) => (
            <li key={note.id}>
              <strong>{note.title}</strong>
              <p>{note.body}</p>
              <span className="text-xs text-secondary">
                Source: {note.date} · {note.time}
              </span>
            </li>
          ))}
        </ul>
        <Button
          variant="outline"
          onClick={() => {
            void navigator.clipboard
              .writeText(
                matches.map((note) => `${note.title}: ${note.body}`).join('\n'),
              )
              .then(
                () => announce('Summary copied.'),
                () =>
                  announce(
                    'Copy unavailable. Select and copy the summary manually.',
                  ),
              );
          }}
        >
          <Copy size={16} /> Copy summary
        </Button>
      </ConfirmDialog>
    </>
  );
}
