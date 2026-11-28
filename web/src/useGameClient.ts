import { playGameSound } from "./gameAudio";
import { useGameSounds } from "./useGameSounds";
import { playbackSpeed, setPlaybackSpeed } from "./playback";
import { readCompletedMatch, writeCompletedMatch } from "./matchResults";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  PLAYER_CONTROL_REPLACED_CLOSE_CODE,
  playerControlReplacementReason,
  slowClientCloseReason,
} from "./connectionClose";
import { diceForPresentation, nextDiceState, type DiceState } from "./dicePresentation";
import {
  type GameState,
  type InputRequest,
  type SubmitReportMessage,
  decode,
  encode,
} from "./protocol";
import {
  dismissNonblockingPresentation,
  completePresentation,
  enqueuePresentation,
  markPresentationAcknowledging,
  resolvePresentation,
  type PresentationState,
} from "./presentationQueue";
import {
  reportResultState,
  type ReportSubmissionState,
} from "./reportSubmission";
import { usePresentationDirector } from "./usePresentationDirector";

export type { ReportSubmissionState } from "./reportSubmission";

export type { PresentationState } from "./presentationQueue";
export type { DiceState } from "./dicePresentation";

export type ConnectionStatus = "disconnected" | "connecting" | "connected";

export interface GameClientState {
  status: ConnectionStatus;
  uri: string;
  playerId: number | null;
  gameId: string | null;
  gameState: GameState | null;
  pendingRequest: InputRequest | null;
  logs: string[];
  dice: DiceState | null;
  presentations: PresentationState[];
  gameOverWinner: number | null | undefined;
  responsePending: boolean;
  error: string | null;
  reportSubmission: ReportSubmissionState;
}

const MAX_LOGS = 240;
const LOCAL_DEFAULT_GAME_ID = "default";
const LOCAL_DEFAULT_PLAYER_ID = 0;

function appendLog(logs: string[], message: string): string[] {
  return [...logs, message].slice(-MAX_LOGS);
}

function shouldClaimLocalDefaultPlayer(uri: string): boolean {
  try {
    const parsed = new URL(uri);
    return ["localhost", "127.0.0.1", "::1", "[::1]"].includes(parsed.hostname);
  } catch {
    return uri.includes("localhost") || uri.includes("127.0.0.1");
  }
}

function closeSocket(socket: WebSocket | null): Promise<void> {
  if (!socket || socket.readyState === WebSocket.CLOSED) {
    return Promise.resolve();
  }

  return new Promise((resolve) => {
    let timeoutId: number | null = null;
    const finish = () => {
      if (timeoutId !== null) {
        window.clearTimeout(timeoutId);
      }
      socket.removeEventListener("close", finish);
      resolve();
    };

    socket.addEventListener("close", finish, { once: true });
    timeoutId = window.setTimeout(finish, 750);

    if (socket.readyState !== WebSocket.CLOSING) {
      socket.close();
    }
  });
}

export function useGameClient(defaultUri: string, rendererReady = true, nativeBoard = false) {
  const [playback, setPlayback] = useState({ speed: 1, local: false, canClaimAll: false });
  // A second Tab tap may arrive before the server echoes the first speed.
  const lastRequestedSpeed = useRef<number | null>(null);
  const controlledPlayers = useRef<number[]>([]);
  const pendingPlayer = useRef<number | null>(null);
  const pendingInputType = useRef<InputRequest["type"] | null>(null);
  const audioState = useRef<GameState | null>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const connectionIdRef = useRef(0);
  const playerIdRef = useRef<number | null>(null);
  const gameIdRef = useRef<string | null>(null);
  const responsePendingRef = useRef(false);
  const notificationIdRef = useRef(0);
  const presentationAckPendingRef = useRef(new Set<string>());
  const activePresentationRef = useRef<PresentationState | null>(null);
  const [clientState, setClientState] = useState<GameClientState>(() => {
    const completed = readCompletedMatch();
    return {
    status: "disconnected",
    uri: completed?.uri ?? defaultUri,
    playerId: completed?.playerId ?? null,
    gameId: null,
    gameState: completed?.state ?? null,
    pendingRequest: null,
    logs: [],
    dice: null,
    presentations: [],
    gameOverWinner: completed ? completed.winner : undefined,
    responsePending: false,
    error: null,
    reportSubmission: { status: "idle" },
  }; });

  const disconnect = useCallback(() => {
    writeCompletedMatch(null);
    connectionIdRef.current += 1;
    void closeSocket(socketRef.current);
    socketRef.current = null;
    playerIdRef.current = null;
    gameIdRef.current = null;
    responsePendingRef.current = false;
    presentationAckPendingRef.current.clear();
    setClientState((current) => ({
      ...current,
      status: "disconnected",
      playerId: null,
      gameId: null,
      gameState: null,
      pendingRequest: null,
      dice: null,
      presentations: [],
      gameOverWinner: undefined,
      responsePending: false,
    }));
  }, []);

  const send = useCallback((message: Parameters<typeof encode>[0]) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      setClientState((current) => ({
        ...current,
        error: "WebSocket is not connected.",
      }));
      return false;
    }
    socket.send(encode(message));
    return true;
  }, []);

  const togglePlaybackSpeed = useCallback(() => {
    const speed = (lastRequestedSpeed.current ?? playbackSpeed()) === 2 ? 1 : 2;
    if (send({ msg: "playback_speed", speed, game_id: gameIdRef.current ?? undefined })) {
      lastRequestedSpeed.current = speed;
    }
  }, [send]);

  const connect = useCallback(
    async (uri: string) => {
      writeCompletedMatch(null);
      controlledPlayers.current = []; pendingPlayer.current = null;
      pendingInputType.current = null;
      audioState.current = null;
      lastRequestedSpeed.current = null;
      setPlaybackSpeed(1); setPlayback({ speed: 1, local: false, canClaimAll: false });
      const connectionId = connectionIdRef.current + 1;
      connectionIdRef.current = connectionId;
      const previousSocket = socketRef.current;
      socketRef.current = null;
      playerIdRef.current = null;
      gameIdRef.current = null;
      responsePendingRef.current = false;
      presentationAckPendingRef.current.clear();
      setClientState((current) => ({
        ...current,
        uri,
        status: "connecting",
        playerId: null,
        gameId: null,
        gameState: null,
        pendingRequest: null,
        logs: [],
        dice: null,
        presentations: [],
        gameOverWinner: undefined,
        responsePending: false,
        error: null,
      }));

      await closeSocket(previousSocket);
      if (connectionIdRef.current !== connectionId) {
        return;
      }

      const socket = new WebSocket(uri);
      socketRef.current = socket;
      const isCurrentSocket = () => socketRef.current === socket && connectionIdRef.current === connectionId;

      socket.addEventListener("open", () => {
        if (!isCurrentSocket()) {
          return;
        }
        setClientState((current) => ({
          ...current,
          status: "connected",
          logs: appendLog(current.logs, `Connected to ${uri}`),
        }));
        if (shouldClaimLocalDefaultPlayer(uri)) {
          socket.send(
            encode({
              msg: "claim_player",
              player_id: LOCAL_DEFAULT_PLAYER_ID,
              game_id: LOCAL_DEFAULT_GAME_ID,
              force: true,
            }),
          );
        }
      });

      socket.addEventListener("message", (event) => {
        if (!isCurrentSocket()) {
          return;
        }
        const message = decode(String(event.data));
        if (message.msg === "playback_settings") {
          if (!message.local) lastRequestedSpeed.current = null;
          controlledPlayers.current = message.controlled_players;
          setPlaybackSpeed(message.local ? message.speed : 1);
          setPlayback({ speed: message.speed, local: message.local, canClaimAll: message.can_claim_all });
          setClientState(current => ({ ...current }));
          return;
        }
        if (message.msg === "input_rejected" && message.ownership_lost) {
          const reason = message.error || "This browser no longer controls the active player.";
          playerIdRef.current = null;
          gameIdRef.current = null;
          responsePendingRef.current = false;
          presentationAckPendingRef.current.clear();
          setClientState((current) => ({
            ...current,
            status: "disconnected",
            playerId: null,
            gameId: null,
            gameState: null,
            pendingRequest: null,
            dice: null,
            presentations: [],
            gameOverWinner: undefined,
            responsePending: false,
            error: reason,
            logs: appendLog(current.logs, `Control lost: ${reason}`),
          }));
          if (socket.readyState === WebSocket.OPEN) {
            socket.close(PLAYER_CONTROL_REPLACED_CLOSE_CODE, reason);
          }
          return;
        }
        if (message.msg === "state_sync") {
          const previous = audioState.current;
          audioState.current = message.state;
          if (previous && !message.reset_presentation && message.state.players.some(player => {
            const old = previous.players.find(seat => seat.player_id === player.player_id);
            return old?.level === player.level && Object.entries(player.suits)
              .some(([suit, amount]) => amount > (old.suits[suit] ?? 0));
          })) playGameSound("suit-collect");
        }
        setClientState((current) => {
          switch (message.msg) {
            case "assign_player": {
              playerIdRef.current = message.player_id;
              gameIdRef.current = message.game_id ?? null;
              return {
                ...current,
                playerId: message.player_id,
                gameId: message.game_id ?? null,
                logs: appendLog(
                  current.logs,
                  `Assigned Player ${message.player_id}${message.game_id ? ` in ${message.game_id}` : ""}`,
                ),
              };
            }
            case "state_sync":
              return {
                ...current,
                gameId: message.game_id ?? current.gameId,
                gameState: message.state,
                ...(message.reset_presentation ? { presentations: [], pendingRequest: null, dice: null } : {}),
              };
            case "presentation_beat":
              if (document.visibilityState === "hidden") {
                return { ...current, gameState: message.after, presentations: [], pendingRequest: null };
              }
              return {
                ...current,
                gameState: message.after,
                pendingRequest: null,
                responsePending: false,
                dice: message.type === "dice_rolled"
                  ? diceForPresentation(current.dice, message.request_id, message.data) : current.dice,
                presentations: enqueuePresentation(current.presentations, {
                  requestId: message.request_id, type: message.type, playerId: message.player_id,
                  data: message.data, before: message.before, after: message.after,
                  coordinated: true, snapshot: message.snapshot, revision: message.revision, generation: message.generation,
                  driverPlayerId: message.driver_player_id,
                  acknowledgmentPending: presentationAckPendingRef.current.has(message.request_id),
                  requiresAcknowledgment: message.requires_confirmation,
                }),
              };
            case "presentation_driver":
              return { ...current, presentations: current.presentations.map((item) =>
                item.requestId === message.request_id ? { ...item, generation: message.generation,
                  driverPlayerId: message.driver_player_id } : item) };
            case "input_request": {
              responsePendingRef.current = false;
              const request: InputRequest = {
                type: message.type,
                snapshot: message.snapshot,
                player_id: message.player_id,
                data: message.data ?? {},
              };
              const isAssignedPrompt = playerIdRef.current === null || playerIdRef.current === message.player_id || controlledPlayers.current.includes(message.player_id);
              pendingPlayer.current = isAssignedPrompt ? message.player_id : null;
              pendingInputType.current = isAssignedPrompt ? request.type : null;
              return {
                ...current,
                presentations: current.presentations.filter(item => !item.serverResolved || !item.localComplete),
                pendingRequest: isAssignedPrompt ? request : request.type === "AUCTION_BID"
                  ? { ...request, data: { ...request.data, observing: true } } : null,
                responsePending: false,
              };
            }
            case "log":
              return {
                ...current,
                logs: appendLog(current.logs, message.text),
              };
            case "log_retract":
              return {
                ...current,
                logs: current.logs.slice(0, Math.max(0, current.logs.length - message.count)),
              };
            case "ui_notification": {
              if (message.type === "suit_collected") return current;
              notificationIdRef.current += 1;
              const requestId = `notification:${notificationIdRef.current}`;
              return {
                ...current,
                presentations: enqueuePresentation(current.presentations, {
                  requestId,
                  playerId: Number(message.data?.player_id ?? -1),
                  acknowledgmentPending: false,
                  requiresAcknowledgment: false,
                  type: message.type,
                  data: message.data ?? {},
                }),
              };
            }
            case "presentation_request": {
              if (message.coordinated) return current;
              // A barrier follows the completed decision. Retire that prompt so
              // it cannot reappear between the card, its roll, and its result.
              responsePendingRef.current = false;
              return {
                ...current,
                pendingRequest: null,
                responsePending: false,
                dice: message.type === "dice_rolled"
                  ? diceForPresentation(current.dice, message.request_id, message.data ?? {})
                  : current.dice,
                presentations: enqueuePresentation(current.presentations, {
                  requestId: message.request_id,
                  playerId: message.player_id,
                  acknowledgmentPending: presentationAckPendingRef.current.has(message.request_id),
                  requiresAcknowledgment: true,
                  snapshot: message.snapshot,
                  type: message.type,
                  data: message.data ?? {},
                }),
              };
            }
            case "presentation_resolved": {
              presentationAckPendingRef.current.delete(message.request_id);
              return {
                ...current,
                presentations: resolvePresentation(current.presentations, message.request_id),
              };
            }
            case "dice":
              return {
                ...current,
                dice: nextDiceState(current.dice, message),
              };
            case "game_over": {
              responsePendingRef.current = false;
              const finalState = message.state ?? current.gameState;
              if (finalState) writeCompletedMatch({ state: finalState, winner: message.winner,
                uri: current.uri, playerId: current.playerId });
              return {
                ...current,
                gameOverWinner: message.winner,
                gameState: finalState,
                dice: null,
                pendingRequest: null,
                responsePending: false,
                logs: appendLog(current.logs, `Game over. Winner: Player ${message.winner ?? "none"}`),
              };
            }
            case "save_result":
              return {
                ...current,
                logs: appendLog(
                  current.logs,
                  message.success
                    ? `Game saved to ${message.path ?? "server save path"}`
                    : `Save failed: ${message.error ?? "unknown error"}`,
                ),
              };
            case "report_result":
              return {
                ...current,
                reportSubmission: reportResultState(message),
                logs: appendLog(
                  current.logs,
                  message.success && message.issue_id
                    ? `Created report ${message.issue_id}`
                    : `Report failed: ${message.error ?? "unknown error"}`,
                ),
              };
            case "input_rejected":
              responsePendingRef.current = false;
              return {
                ...current,
                error: message.error,
                responsePending: false,
                logs: appendLog(current.logs, `Response rejected: ${message.error}`),
              };
            case "error":
              responsePendingRef.current = false;
              return {
                ...current,
                error: message.error,
                responsePending: false,
                logs: appendLog(current.logs, `Error: ${message.error}`),
              };
            case "game_created":
              gameIdRef.current = message.game_id;
              return {
                ...current,
                gameId: message.game_id,
                logs: appendLog(current.logs, `Created game ${message.game_id}`),
              };
            case "joined_game":
              playerIdRef.current = message.player_id;
              gameIdRef.current = message.game_id;
              return {
                ...current,
                playerId: message.player_id,
                gameId: message.game_id,
                logs: appendLog(current.logs, `Joined game ${message.game_id} as Player ${message.player_id}`),
              };
            case "games_list":
              return {
                ...current,
                logs: appendLog(current.logs, `Found ${message.games.length} open game${message.games.length === 1 ? "" : "s"}`),
              };
            case "game_starting":
              return {
                ...current,
                gameId: message.game_id,
                logs: appendLog(current.logs, `Game ${message.game_id} is starting`),
              };
          }
        });
      });

      socket.addEventListener("close", (event) => {
        if (!isCurrentSocket()) {
          return;
        }
        const replacementReason = playerControlReplacementReason(event.code, event.reason);
        const slowClientReason = slowClientCloseReason(event.code, event.reason);
        const closeReason = replacementReason ?? slowClientReason;
        socketRef.current = null;
        playerIdRef.current = null;
        gameIdRef.current = null;
        responsePendingRef.current = false;
        presentationAckPendingRef.current.clear();
        setClientState((current) => current.gameOverWinner !== undefined && !closeReason ? {
          ...current,
          status: "disconnected",
          pendingRequest: null,
          responsePending: false,
          dice: null,
          // A server shutdown after completion is normal. Drain local presentation
          // work, preserving its endpoints, then expose the durable final results.
          presentations: current.presentations.filter(p => p.coordinated && !p.localComplete).map(p => ({ ...p, serverResolved: true, acknowledgmentPending: true })),
          error: null,
        } : ({
          ...current,
          status: "disconnected",
          playerId: null,
          gameId: null,
          gameState: null,
          pendingRequest: null,
          dice: null,
          presentations: [],
          gameOverWinner: undefined,
          responsePending: false,
          error: closeReason ?? current.error,
          logs: appendLog(
            current.logs,
            replacementReason
              ? `Control moved: ${replacementReason}`
              : slowClientReason
                ? `Disconnected: ${slowClientReason}`
                : "Disconnected from server",
          ),
        }));
      });

      socket.addEventListener("error", () => {
        if (!isCurrentSocket()) {
          return;
        }
        setClientState((current) => ({
          ...current,
          error: "WebSocket connection error.",
          logs: appendLog(current.logs, "WebSocket connection error."),
        }));
      });
    },
    [],
  );

  const submitResponse = useCallback(
    (value: unknown) => {
      if (pendingPlayer.current === null || responsePendingRef.current || activePresentationRef.current?.coordinated) {
        return false;
      }
      const sent = send({
        msg: "input_response",
        value,
        player_id: pendingPlayer.current ?? playerIdRef.current ?? undefined,
        game_id: gameIdRef.current ?? undefined,
      });
      if (!sent) {
        return false;
      }
      if (pendingInputType.current !== "CHOOSE_PATH") {
        playGameSound(value === false || value === null || value === "undo" ? "menu-cancel" : "menu-confirm");
      }
      responsePendingRef.current = true;
      setClientState((current) => ({
        ...current,
        responsePending: true,
      }));
      return true;
    },
    [send],
  );

  const saveGame = useCallback(
    (saveName?: string) => {
      send({
        msg: "save_game",
        player_id: playerIdRef.current ?? undefined,
        save_name: saveName,
        game_id: gameIdRef.current ?? undefined,
      });
    },
    [send],
  );

  const requestSync = useCallback(() => {
    send({
      msg: "sync_request",
      game_id: gameIdRef.current ?? undefined,
    });
  }, [send]);

  const submitReport = useCallback(
    (report: Omit<SubmitReportMessage, "msg" | "player_id" | "game_id">) => {
      setClientState((current) => ({
        ...current,
        reportSubmission: { status: "submitting" },
      }));
      const sent = send({
        msg: "submit_report",
        ...report,
        player_id: playerIdRef.current ?? undefined,
        game_id: gameIdRef.current ?? undefined,
      });
      if (!sent) {
        setClientState((current) => ({
          ...current,
          reportSubmission: { status: "error", error: "The game server is not connected." },
        }));
      }
      return sent;
    },
    [send],
  );

  const clearReportSubmission = useCallback(() => {
    setClientState((current) => ({
      ...current,
      reportSubmission: { status: "idle" },
    }));
  }, []);

  const acknowledgePresentation = useCallback((requestId: string) => {
    if (presentationAckPendingRef.current.has(requestId)) {
      return;
    }
    const sent = send({
      msg: "presentation_ack",
      request_id: requestId,
      player_id: activePresentationRef.current?.playerId ?? playerIdRef.current ?? undefined,
      game_id: gameIdRef.current ?? undefined,
    });
    if (!sent) {
      return;
    }
    presentationAckPendingRef.current.add(requestId);
    setClientState((current) => {
      return {
        ...current,
        presentations: markPresentationAcknowledging(current.presentations, requestId),
      };
    });
  }, [send]);

  const dismissPresentation = useCallback((requestId: string) => {
    setClientState((current) => ({
      ...current,
      presentations: dismissNonblockingPresentation(current.presentations, requestId),
    }));
  }, []);

  const finishPresentation = useCallback((requestId: string) => {
    setClientState((current) => ({ ...current,
      presentations: completePresentation(current.presentations, requestId) }));
  }, []);
  const acting = clientState.presentations[0]?.playerId ?? clientState.pendingRequest?.player_id;
  const effectivePlayer = acting !== undefined && controlledPlayers.current.includes(acting) ? acting : clientState.playerId;
  const director = usePresentationDirector(clientState.presentations[0] ?? null,
    effectivePlayer, finishPresentation, acknowledgePresentation, rendererReady, nativeBoard);
  activePresentationRef.current = director.beat;
  useGameSounds(director.beat, director.beat?.coordinated ? null : clientState.pendingRequest,
    nativeBoard, clientState.status === "connected" && rendererReady);
  const confirmPresentation = useCallback((requestId: string) => {
    const active = activePresentationRef.current;
    if (active?.requestId !== requestId || (active.coordinated && !active.canContinue)) return;
    if (!presentationAckPendingRef.current.has(requestId) && active.type !== "dice_spinning") playGameSound("menu-confirm");
    acknowledgePresentation(requestId);
  }, [acknowledgePresentation]);
  const readySent = useRef("");
  useEffect(() => {
    const beat = clientState.presentations[0];
    const key = `${connectionIdRef.current}:${beat?.requestId}:${beat?.generation}`;
    if (clientState.status === "connected" && beat?.coordinated && beat.localComplete && beat.driverPlayerId === clientState.playerId && readySent.current !== key) {
      if (send({ msg: "presentation_ready", request_id: beat.requestId, generation: beat.generation!, game_id: gameIdRef.current ?? undefined })) readySent.current = key;
    }
  }, [clientState.presentations, clientState.playerId, clientState.status, send]);
  useEffect(() => {
    if (clientState.status !== "connected" || clientState.playerId === null) return;
    let wasHidden = document.visibilityState === "hidden";
    const report = () => send({ msg: "presentation_client", visible: document.visibilityState !== "hidden", game_id: gameIdRef.current ?? undefined });
    const visibility = () => {
      report();
      if (document.visibilityState === "hidden") {
        setClientState((current) => ({ ...current, presentations: [], pendingRequest: null }));
      }
      if (wasHidden && document.visibilityState !== "hidden") requestSync();
      wasHidden = document.visibilityState === "hidden";
    };
    report();
    const timer = window.setInterval(report, 2000);
    document.addEventListener("visibilitychange", visibility);
    return () => { clearInterval(timer); document.removeEventListener("visibilitychange", visibility); };
  }, [clientState.status, clientState.playerId, send, requestSync]);

  useEffect(() => () => {
    connectionIdRef.current += 1;
    void closeSocket(socketRef.current);
    socketRef.current = null;
  }, []);

  return {
    playback,
    togglePlaybackSpeed,
    claimLocalPlayers: () => send({ msg: "claim_local_players", game_id: gameIdRef.current ?? undefined }),
    clientState: { ...clientState, playerId: effectivePlayer,
      gameState: director.displayState ?? clientState.gameState,
      presentations: director.beat ? [director.beat, ...clientState.presentations.slice(1)] : clientState.presentations,
      pendingRequest: director.beat?.coordinated ? null : clientState.pendingRequest,
      gameOverWinner: director.beat?.coordinated ? undefined : clientState.gameOverWinner,
    },
    presentationMotion: director.motion,
    connect,
    disconnect,
    submitResponse,
    saveGame,
    requestSync,
    submitReport,
    clearReportSubmission,
    acknowledgePresentation: confirmPresentation,
    dismissPresentation,
  };
}
