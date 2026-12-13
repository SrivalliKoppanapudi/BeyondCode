import { useState } from 'react';
import { Sparkles, Send, ArrowUpRight, BookOpen, Check } from 'lucide-react';
import { Card, Heading, Badge, Empty } from '@/components/shared';
import { Button } from '@/components/ui/button';
import { resources } from '@/lib/mock-data';
import { resourceMatches } from '@/lib/model';
export function Assistant({
  initialMessage = '',
  onPlanner,
  onMemory,
}: {
  initialMessage?: string;
  onPlanner: () => void;
  onMemory: (text: string) => void;
}) {
  const [message, setMessage] = useState(initialMessage);
  const [messages, setMessages] = useState<string[]>([]);
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);
  const [simulateFailure, setSimulateFailure] = useState(false);
  const [memory, setMemory] = useState<string | null>(null);
  const [resourceQuery, setResourceQuery] = useState('');
  const send = () => {
    if (!message.trim()) return;
    setPending(true);
    setFailed(false);
    setTimeout(() => {
      setPending(false);
      if (simulateFailure) {
        setFailed(true);
        return;
      }
      setMessages([...messages, message]);
      if (/remember/i.test(message))
        setMemory(message.replace(/^remember\s*(that)?\s*/i, ''));
      setMessage('');
    }, 300);
  };
  return (
    <>
      <Heading
        eyebrow="A LITTLE CLARITY, ON DEMAND"
        title="Think it through together."
        description="A quiet space to untangle your day and find a useful next step."
      />
      <div className="assistant-layout">
        <Card className="chat-card">
          <div className="chat-top">
            <span className="feature-icon small">
              <Sparkles size={19} />
            </span>
            <div>
              <h3>BeyondCode assistant</h3>
              <p className="text-xs text-secondary">
                Scripted demo · no AI connection
              </p>
            </div>
            <Badge tone="green">Local preview</Badge>
          </div>
          <div className="chat-messages">
            <p className="message assistant-message">
              Hi Alex. You’ve made good headway today. Need to shift your
              evening, capture a thought, or find something to learn?
            </p>
            <p className="message assistant-message">
              Your fixed dinner and wind-down are protected. Let’s make the rest
              of the day work around them.
            </p>
            <div className="suggestions">
              <Button variant="outline" onClick={onPlanner}>
                My workday is running late <ArrowUpRight size={14} />
              </Button>
              <Button
                variant="outline"
                onClick={() =>
                  setMessage(
                    'Remember that I prefer short evening study sessions',
                  )
                }
              >
                Remember a preference
              </Button>
            </div>
            {messages.map((text, index) => (
              <div key={index}>
                <p className="message user-message">{text}</p>
                <p className="message assistant-message">
                  {/remember/i.test(text)
                    ? 'Review the exact preference below before saving it.'
                    : 'This prototype uses scripted responses. You can explore a plan revision or browse the sample resources.'}
                </p>
              </div>
            ))}
            {memory && (
              <div className="memory-preview">
                <Badge tone="blue">Memory preview</Badge>
                <p className="my-3">{memory}</p>
                <p className="text-xs text-secondary mb-3">
                  This preference cannot authorize actions or override your
                  settings.
                </p>
                <div className="flex gap-2">
                  <Button
                    onClick={() => {
                      onMemory(memory);
                      setMemory(null);
                    }}
                  >
                    Confirm local memory <Check size={15} />
                  </Button>
                  <Button variant="ghost" onClick={() => setMemory(null)}>
                    Reject
                  </Button>
                </div>
              </div>
            )}
            {pending && (
              <p role="status" className="text-secondary">
                Preparing demo response…
              </p>
            )}
            {failed && (
              <div role="alert" className="notice warning">
                The simulated response failed. Your message is preserved.
                <Button variant="outline" onClick={send}>
                  Retry
                </Button>
              </div>
            )}
          </div>
          <form
            className="composer"
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
          >
            <label htmlFor="assistant-message" className="sr-only">
              Message the assistant
            </label>
            <textarea
              id="assistant-message"
              rows={2}
              maxLength={2000}
              placeholder="What’s on your mind?"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
            />
            <Button
              type="submit"
              size="icon"
              aria-label="Send message"
              disabled={!message.trim() || pending}
            >
              <Send size={18} />
            </Button>
          </form>
          <label className="checkbox-label text-xs text-secondary">
            <input
              type="checkbox"
              checked={simulateFailure}
              onChange={(e) => setSimulateFailure(e.target.checked)}
            />{' '}
            Simulate response failure
          </label>
        </Card>
        <div>
          <Card>
            <div className="flex gap-2 items-center mb-4">
              <BookOpen size={19} className="text-primary" />
              <h2>A good next read</h2>
            </div>
            <p className="text-sm text-secondary mb-4">
              Sample free resources. No personal context leaves your browser.
            </p>
            <label htmlFor="resource-query" className="text-sm font-medium">
              Find a resource
            </label>
            <input
              id="resource-query"
              className="w-full mt-2"
              placeholder="Try system design"
              value={resourceQuery}
              onChange={(e) => setResourceQuery(e.target.value)}
            />
            {resourceMatches(resourceQuery) ? (
              resources.map((resource) => (
                <div key={resource.title} className="resource-card">
                  <Badge>{resource.tag}</Badge>
                  <h3 className="mt-3">{resource.title}</h3>
                  <p className="text-sm text-secondary my-2">
                    {resource.description}
                  </p>
                  <a
                    href={resource.url}
                    target="_blank"
                    rel="noreferrer"
                    className="resource-link"
                  >
                    {resource.domain}
                    <ArrowUpRight size={15} />
                    <span className="sr-only"> (opens in new tab)</span>
                  </a>
                </div>
              ))
            ) : (
              <Empty
                title="No matching resource."
                description="Try system design or TypeScript."
              />
            )}
          </Card>
          <p className="text-xs text-secondary p-4">
            Future external AI processing requires separate consent. This demo
            sends no messages or work notes to a provider.
          </p>
        </div>
      </div>
    </>
  );
}
