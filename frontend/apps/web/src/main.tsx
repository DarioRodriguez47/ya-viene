import "@fontsource/fira-code/latin-600.css";
import "@fontsource/lexend/latin-700.css";
import "@fontsource/lexend/latin-800.css";
import "@fontsource/open-sans/latin-500.css";
import "@fontsource/open-sans/latin-600.css";
import "@fontsource/open-sans/latin-700.css";
import "./shared/tokens.css";
import "./shared/base.css";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { App } from "./app/App";
import { createBrowserServices } from "./app/browserServices";
import { ServicesProvider } from "./shared/services";

const RETRY_WHEN_DOWN_MS = 4_000;

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      retry: 1,
      refetchInterval: (query) => (query.state.status === "error" ? RETRY_WHEN_DOWN_MS : false),
    },
  },
});

const root = document.getElementById("root");
if (!root) throw new Error("#root is missing");

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ServicesProvider value={createBrowserServices(window.location)}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </ServicesProvider>
    </QueryClientProvider>
  </StrictMode>,
);
