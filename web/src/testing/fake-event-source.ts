/** Test double of the browser EventSource, driven by the test (jsdom has no EventSource). */
export class FakeEventSource extends EventTarget {
  /** Every instance created, most recent last. */
  static readonly instances: FakeEventSource[] = [];

  closed = false;

  constructor(readonly url: string) {
    super();
    FakeEventSource.instances.push(this);
  }

  static latest(): FakeEventSource {
    const latest = FakeEventSource.instances.at(-1);
    if (!latest) throw new Error('No EventSource was created');
    return latest;
  }

  static reset(): void {
    FakeEventSource.instances.length = 0;
  }

  static create = (url: string): EventSource => new FakeEventSource(url) as unknown as EventSource;

  open(): void {
    this.dispatchEvent(new Event('open'));
  }

  emit(type: string, data: unknown): void {
    this.dispatchEvent(new MessageEvent(type, { data: JSON.stringify(data) }));
  }

  fail(): void {
    this.dispatchEvent(new Event('error'));
  }

  close(): void {
    this.closed = true;
  }
}
