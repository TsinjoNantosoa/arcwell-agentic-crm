import { dataProvider } from "./data-provider";
export const searchApi = {
  search: (query: string) => dataProvider.globalSearch(query),
};
