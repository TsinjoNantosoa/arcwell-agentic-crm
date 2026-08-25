import { dataProvider } from "./data-provider";
export const callsApi = {
  list: () => dataProvider.getCalls(),
  detail: (id: string) => dataProvider.getCall(id),
};
