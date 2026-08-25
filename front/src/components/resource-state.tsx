import { AlertTriangle, ArrowLeft, RefreshCcw } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Button, Card, PageLoader } from "./ui";

export function ResourceState({
  loading,
  error,
  missing,
  resource = "resource",
  onRetry,
  children,
}: {
  loading: boolean;
  error?: Error | null;
  missing?: boolean;
  resource?: string;
  onRetry?: () => void;
  children: React.ReactNode;
}) {
  const navigate = useNavigate();
  if (loading) return <PageLoader />;
  if (error)
    return (
      <Card className="resource-state">
        <AlertTriangle />
        <h2>Unable to load {resource}</h2>
        <p>{error.message}</p>
        {onRetry && (
          <Button onClick={onRetry}>
            <RefreshCcw />
            Retry
          </Button>
        )}
      </Card>
    );
  if (missing)
    return (
      <Card className="resource-state">
        <span>404</span>
        <h2>{resource} not found</h2>
        <p>The requested ID does not exist or is no longer available.</p>
        <Button variant="outline" onClick={() => navigate(-1)}>
          <ArrowLeft />
          Go back
        </Button>
      </Card>
    );
  return <>{children}</>;
}
