import { Component, type ErrorInfo, type ReactNode } from "react";
import { AlertTriangle } from "lucide-react";
import { Button } from "../components/ui";

export class ErrorBoundary extends Component<
  { children: ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false };
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("Critical render error", error, info);
  }
  render() {
    if (this.state.hasError)
      return (
        <div className="status-page">
          <AlertTriangle />
          <h1>Something went wrong</h1>
          <p>
            The workspace hit an unexpected rendering error. Your data was not
            changed.
          </p>
          <Button onClick={() => location.reload()}>Reload workspace</Button>
        </div>
      );
    return this.props.children;
  }
}
