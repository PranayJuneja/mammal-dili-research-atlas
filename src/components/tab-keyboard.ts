import type { KeyboardEvent } from "react";

export function selectTabWithKeyboard(event: KeyboardEvent<HTMLDivElement>) {
  if (!(event.target instanceof HTMLButtonElement)) return;
  const tabs = Array.from(event.currentTarget.querySelectorAll<HTMLButtonElement>('[role="tab"]'));
  const current = tabs.indexOf(event.target);
  if (current === -1) return;

  let next;
  switch (event.key) {
    case "Home":
      next = 0;
      break;
    case "End":
      next = tabs.length - 1;
      break;
    case "ArrowLeft":
    case "ArrowUp":
      next = (current + tabs.length - 1) % tabs.length;
      break;
    case "ArrowRight":
    case "ArrowDown":
      next = (current + 1) % tabs.length;
      break;
    default:
      return;
  }

  event.preventDefault();
  tabs[next].click();
  tabs[next].focus();
}
