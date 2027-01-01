import { useEffect, useRef, useState } from 'react';
import { useLocation } from 'react-router';
import { useIntl } from '../i18n';
import { ChatState } from '../types/chatState';
import { getTextAndImageContent, type Message } from '../types/message';
import { chatStateMessages } from './chatStateMessages';

interface ChatStatusProps {
  chatState: ChatState;
  messages: Message[];
}

/**
 * Tells a screen reader what the chat window shows: that goose is working, that
 * it waits for an answer to a question, and what it has answered.
 */
export function ChatStatus({ chatState, messages }: ChatStatusProps) {
  const intl = useIntl();
  const [said, setSaid] = useState('');
  const before = useRef(chatState);

  useEffect(() => {
    const was = before.current;
    before.current = chatState;
    if (was === chatState) {
      return;
    }
    if (chatState === ChatState.Idle) {
      const last = messages[messages.length - 1];
      const answered = was !== ChatState.LoadingConversation && last?.role === 'assistant';
      setSaid(answered ? getTextAndImageContent(last).textContent.trim() : '');
    } else if (was === ChatState.Idle || chatState === ChatState.WaitingForUserInput) {
      setSaid(intl.formatMessage(chatStateMessages[chatState]));
    }
  }, [chatState, messages, intl]);

  return (
    <div role="status" className="sr-only">
      {said}
    </div>
  );
}

const LOOKS = 12;
const LOOK_EVERY_MS = 250;

/** Tells a screen reader which page has opened: its heading. */
export function PageStatus() {
  const { pathname } = useLocation();
  const [said, setSaid] = useState('');
  const shown = useRef(pathname);

  useEffect(() => {
    if (shown.current === pathname) {
      return;
    }
    shown.current = pathname;
    setSaid('');
    let looks = 0;
    const timer = window.setInterval(() => {
      const heading = Array.from(document.querySelectorAll('h1')).find(
        (h1) => h1.getClientRects().length > 0
      );
      looks += 1;
      if (heading?.textContent) {
        setSaid(heading.textContent);
      }
      if (heading?.textContent || looks >= LOOKS) {
        window.clearInterval(timer);
      }
    }, LOOK_EVERY_MS);
    return () => window.clearInterval(timer);
  }, [pathname]);

  return (
    <div role="status" className="sr-only">
      {said}
    </div>
  );
}
