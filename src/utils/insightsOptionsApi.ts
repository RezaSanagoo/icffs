import { fetchAPI } from './api'

export interface StoryInsightsOption {
  id: number;
  name: string;
  key: string;
  percent_of_views: number;
  order: number;
  enabled: boolean;
}

export async function getStoryInsightsOptions(): Promise<StoryInsightsOption[]> {
  const res = await fetchAPI<{ options: StoryInsightsOption[] }>('/story-insights-options/');
  return res.options;
}
