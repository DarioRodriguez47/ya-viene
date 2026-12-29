export interface SocketHandlers {
  onMessage(data: string): void;
  onClose(code: number): void;
}

export interface Socket {
  close(): void;
}

export type OpenSocket = (url: string, handlers: SocketHandlers) => Socket;

/** The part of the WHATWG WebSocket that browsers and React Native share. */
export interface WebSocketLike {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  onmessage: ((event: any) => void) | null;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  onclose: ((event: any) => void) | null;
  close(): void;
}

export function webSocketOpener(create: (url: string) => WebSocketLike): OpenSocket {
  return (url, handlers) => {
    const socket = create(url);
    socket.onmessage = (event: { data: unknown }) => handlers.onMessage(String(event.data));
    socket.onclose = (event: { code: number }) => handlers.onClose(event.code);
    return {
      close() {
        socket.onmessage = null;
        socket.onclose = null;
        socket.close();
      },
    };
  };
}
