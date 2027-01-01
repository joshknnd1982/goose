import { ChatState } from '../types/chatState';
import { defineMessages } from '../i18n';

const i18n = defineMessages({
  loadingConversation: {
    id: 'loadingGoose.loadingConversation',
    defaultMessage: 'loading conversation...',
  },
  thinking: {
    id: 'loadingGoose.thinking',
    defaultMessage: 'goose is thinking…',
  },
  streaming: {
    id: 'loadingGoose.streaming',
    defaultMessage: 'goose is working on it…',
  },
  waiting: {
    id: 'loadingGoose.waiting',
    defaultMessage: 'goose is waiting…',
  },
  compacting: {
    id: 'loadingGoose.compacting',
    defaultMessage: 'goose is compacting the conversation...',
  },
  idle: {
    id: 'loadingGoose.idle',
    defaultMessage: 'goose is working on it…',
  },
  restartingAgent: {
    id: 'loadingGoose.restartingAgent',
    defaultMessage: 'restarting session...',
  },
});

/** What goose is doing, in words: shown in the chat window, and told to a screen reader. */
export const chatStateMessages: Record<ChatState, (typeof i18n)[keyof typeof i18n]> = {
  [ChatState.LoadingConversation]: i18n.loadingConversation,
  [ChatState.Thinking]: i18n.thinking,
  [ChatState.Streaming]: i18n.streaming,
  [ChatState.WaitingForUserInput]: i18n.waiting,
  [ChatState.Compacting]: i18n.compacting,
  [ChatState.Idle]: i18n.idle,
  [ChatState.RestartingAgent]: i18n.restartingAgent,
};
