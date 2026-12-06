import { useCallback, useEffect, useRef, useState } from "react";

const TOKEN_KEY = "hai-experiment-token"; // sessionStorage = one participant per tab

function wsUrl() {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/ws`;
}

/**
 * Talks to the backend over one WebSocket.
 * The server owns all game state; we just render the latest snapshot.
 * Reconnects automatically (same seat) using a token kept in sessionStorage.
 */
export function useExperiment() {
  const [state, setState] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | connecting | connected | reconnecting
  const wsRef = useRef(null);
  const leavingRef = useRef(false);
  const retryRef = useRef(null);

  const connect = useCallback(() => {
    leavingRef.current = false;
    setStatus((s) => (s === "idle" ? "connecting" : "reconnecting"));
    const ws = new WebSocket(wsUrl());
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ type: "join", token: sessionStorage.getItem(TOKEN_KEY) }));
      setStatus("connected");
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.type === "joined") {
        sessionStorage.setItem(TOKEN_KEY, msg.token);
      } else if (msg.type === "state") {
        // convert "ms remaining" into a local deadline (no clock-sync issues)
        const deadline = msg.ends_in_ms != null ? Date.now() + msg.ends_in_ms : null;
        setState({ ...msg, deadline });
      } else if (msg.type === "chat") {
        setState((s) => {
          if (!s || s.messages.some((m) => m.id === msg.message.id)) return s;
          return { ...s, messages: [...s.messages, msg.message] };
        });
      }
    };

    ws.onclose = () => {
      if (wsRef.current !== ws || leavingRef.current) return;
      setStatus("reconnecting");
      retryRef.current = setTimeout(connect, 1500);
    };
  }, []);

  // resume automatically after a page reload
  useEffect(() => {
    if (sessionStorage.getItem(TOKEN_KEY)) connect();
    return () => {
      clearTimeout(retryRef.current);
      leavingRef.current = true;
      wsRef.current?.close();
    };
  }, [connect]);

  const send = useCallback((payload) => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(payload));
  }, []);

  const sendChat = useCallback((text) => send({ type: "chat", text }), [send]);
  const vote = useCallback((target) => send({ type: "vote", target }), [send]);

  const leave = useCallback(() => {
    leavingRef.current = true;
    clearTimeout(retryRef.current);
    wsRef.current?.close();
    wsRef.current = null;
    sessionStorage.removeItem(TOKEN_KEY);
    setState(null);
    setStatus("idle");
  }, []);

  return { state, status, join: connect, sendChat, vote, leave };
}
