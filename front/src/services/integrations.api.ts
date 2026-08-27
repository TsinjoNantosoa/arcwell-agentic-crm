import { dataProvider } from "./data-provider";
export const integrationsApi = {
  list: () => dataProvider.getIntegrations(),
  detail: (id: string) => dataProvider.getIntegration(id),
  sync: (id: string) => dataProvider.syncIntegration(id),
};
