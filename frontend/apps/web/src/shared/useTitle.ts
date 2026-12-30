import { useEffect } from "react";

const SITE = "Ya viene";

/** Writes the one title of the document, so each tab says what it shows. */
export function useTitle(subject: string) {
  useEffect(() => {
    document.title = `${subject} | ${SITE}`;
    return () => {
      document.title = SITE;
    };
  }, [subject]);
}
