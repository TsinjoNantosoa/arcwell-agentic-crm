import * as Dialog from "@radix-ui/react-dialog";
import { Braces, Copy, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "./ui";

export function TechnicalDetails({
  title = "Technical details",
  details,
}: {
  title?: string;
  details: Record<string, unknown>;
}) {
  const json = JSON.stringify(details, null, 2);
  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>
        <Button variant="outline" size="sm">
          <Braces />
          {title}
        </Button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay" />
        <Dialog.Content className="tech-drawer">
          <header>
            <div>
              <Dialog.Title>{title}</Dialog.Title>
              <Dialog.Description>
                Demo telemetry prepared for the future backend contract.
              </Dialog.Description>
            </div>
            <Dialog.Close className="icon-button">
              <X />
            </Dialog.Close>
          </header>
          <div className="tech-summary">
            {Object.entries(details)
              .filter(([, value]) => typeof value !== "object")
              .map(([key, value]) => (
                <div key={key}>
                  <span>{key.replaceAll("_", " ")}</span>
                  <strong>{String(value)}</strong>
                </div>
              ))}
          </div>
          <pre>{json}</pre>
          <footer>
            <Button
              variant="outline"
              onClick={() => {
                void navigator.clipboard.writeText(json);
                toast.success("Technical details copied");
              }}
            >
              <Copy />
              Copy JSON
            </Button>
          </footer>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
