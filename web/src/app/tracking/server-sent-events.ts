import { InjectionToken } from '@angular/core';
import { Observable } from 'rxjs';

/** Creates the browser EventSource; replaced by a fake in unit tests (no EventSource in jsdom). */
export const EVENT_SOURCE_FACTORY = new InjectionToken<(url: string) => EventSource>(
  'EVENT_SOURCE_FACTORY',
  {
    providedIn: 'root',
    factory: () => (url: string) => new EventSource(url),
  },
);

export type ServerSentEvent<T> = { type: 'open' } | { type: 'message'; data: T };

/**
 * Wraps an EventSource into an Observable that emits `open` once connected, then the parsed JSON
 * data of each `eventName` event.
 *
 * Any error (back-end stopped, proxy error) closes the EventSource and errors the Observable, so that
 * the caller decides how to reconnect (see `retry`): the browser does not retry by itself after
 * some failures, for example when the dev proxy answers 502.
 */
export function serverSentEvents<T>(
  createEventSource: (url: string) => EventSource,
  url: string,
  eventName: string,
): Observable<ServerSentEvent<T>> {
  return new Observable<ServerSentEvent<T>>((subscriber) => {
    const source = createEventSource(url);
    const onOpen = () => subscriber.next({ type: 'open' });
    const onMessage = (event: Event) => {
      try {
        subscriber.next({
          type: 'message',
          data: JSON.parse((event as MessageEvent<string>).data) as T,
        });
      } catch (error) {
        subscriber.error(error);
      }
    };
    const onError = () =>
      subscriber.error(new Error(`Server-sent events stream ${url} interrupted`));

    source.addEventListener('open', onOpen);
    source.addEventListener(eventName, onMessage);
    source.addEventListener('error', onError);
    return () => {
      source.removeEventListener('open', onOpen);
      source.removeEventListener(eventName, onMessage);
      source.removeEventListener('error', onError);
      source.close();
    };
  });
}
