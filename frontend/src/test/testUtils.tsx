import { ReactElement } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RenderOptions, render } from '@testing-library/react';
import { MemoryRouter, MemoryRouterProps } from 'react-router-dom';

type RenderWithProvidersOptions = {
  route?: string;
  routerProps?: Omit<MemoryRouterProps, 'initialEntries'>;
  queryClient?: QueryClient;
} & Omit<RenderOptions, 'wrapper'>;

export const createTestQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
      mutations: {
        retry: false,
      },
    },
    logger: {
      log: console.log,
      warn: console.warn,
      error: () => {
        /* swallow expected query errors in tests */
      },
    },
  });

export const renderWithProviders = (
  ui: ReactElement,
  { route = '/', routerProps, queryClient, ...renderOptions }: RenderWithProvidersOptions = {},
) => {
  const client = queryClient ?? createTestQueryClient();

  const Wrapper = ({ children }: { children?: React.ReactNode }) => (
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[route]} {...routerProps}>
        {children}
      </MemoryRouter>
    </QueryClientProvider>
  );

  return {
    queryClient: client,
    ...render(ui, { wrapper: Wrapper, ...renderOptions }),
  };
};

