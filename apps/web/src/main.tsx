import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import GitHubPagesApp from "./GitHubPagesApp";
import "./styles.css";

const root = ReactDOM.createRoot(document.getElementById("root")!);
const queryClient = new QueryClient();

if (import.meta.env.VITE_GITHUB_PAGES === "true") {
  root.render(
    <React.StrictMode>
      <GitHubPagesApp />
    </React.StrictMode>
  );
} else {
  root.render(
    <React.StrictMode>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </React.StrictMode>
  );
}
