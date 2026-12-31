import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { IntlTestWrapper } from '../../i18n/test-utils';
import ProviderSelector from './ProviderSelector';

vi.mock('../../acp/providers', () => ({
  acpListSetupProviderDetails: async () => [],
  acpListCatalogProviderDetails: async () => [],
}));
vi.mock('../../contexts/FeaturesContext', () => ({
  useFeatures: () => ({ localInference: true }),
}));
vi.mock('./LocalModelPicker', () => ({ default: () => <p>Local model picker</p> }));

describe.each([
  { name: /^Use a Local Model.*No API key/, tabs: 1, opens: 'Local model picker' },
  { name: /^Connect to a Provider.*OpenAI/, tabs: 2, opens: 'Add a custom provider' },
])('ProviderSelector choice $name', ({ name, tabs, opens }) => {
  it.each(['{Enter}', ' '])('is a button that Tab reaches and "%s" presses', async (key) => {
    const user = userEvent.setup();
    const onFirstSelection = vi.fn();
    render(<ProviderSelector onConfigured={vi.fn()} onFirstSelection={onFirstSelection} />, {
      wrapper: IntlTestWrapper,
    });
    const choice = screen.getByRole('button', { name });
    expect(choice).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByText(opens)).not.toBeInTheDocument();

    for (let i = 0; i < tabs; i++) await user.tab();
    expect(choice).toHaveFocus();
    await user.keyboard(key);

    expect(choice).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByText(opens)).toBeInTheDocument();
    expect(onFirstSelection).toHaveBeenCalledOnce();
  });
});
