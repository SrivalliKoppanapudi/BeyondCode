type UiEventInput = {
  operation: 'interaction' | 'render';
  outcome: 'activated' | 'failed';
  duration: number;
};
type UiEvent = UiEventInput & { request_id: string };
const events: UiEvent[] = [];
// Local bounded diagnostics only. No exporter, storage, content, IDs or DOM data.
export function recordUiEvent(input: UiEventInput): void {
  events.push({
    request_id: crypto.randomUUID(),
    operation: input.operation,
    outcome: input.outcome,
    duration: input.duration,
  });
  if (events.length > 100) events.shift();
}
export function readUiEvents(): readonly UiEvent[] {
  return events.map((event) => ({ ...event }));
}
