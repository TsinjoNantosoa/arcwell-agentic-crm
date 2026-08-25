import { dataProvider } from "./data-provider";
export const automationsApi = {
  list: () => dataProvider.getAutomations(),
  detail: (id: string) => dataProvider.getAutomation(id),
  runs: () => dataProvider.getAutomationRuns(),
  run: (id: string) => dataProvider.getAutomationRun(id),
  retry: (id: string) => dataProvider.retryAutomationRun(id),
};
