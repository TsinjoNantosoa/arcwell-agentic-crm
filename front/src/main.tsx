import { StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { AppProvider } from "./app/app-context";
import { ErrorBoundary } from "./app/error-boundary";
import { router } from "./app/router";
import "./styles.css";
import "./styles-v2.css";
import { PageLoader } from "./components/ui";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false },
  },
});
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <AppProvider>
          <Suspense
            fallback={
              <main className="page-content">
                <PageLoader />
              </main>
            }
          >
            <RouterProvider router={router} />
          </Suspense>
          <Toaster richColors position="bottom-right" />
        </AppProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  </StrictMode>,
);
