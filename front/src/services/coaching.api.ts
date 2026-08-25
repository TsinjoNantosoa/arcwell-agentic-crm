import { dataProvider } from "./data-provider";
export const coachingApi = { list: () => dataProvider.getCoaching() };
