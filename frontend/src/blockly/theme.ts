import * as Blockly from 'blockly';

export const OBSIDIAN_THEME = Blockly.Theme.defineTheme('obsidian_ide', {
  name: 'obsidian_ide',
  base: Blockly.Themes.Classic,
  componentStyles: {
    workspaceBackgroundColour: '#090d14',
    toolboxBackgroundColour: '#0e131d',
    toolboxForegroundColour: '#cbd5e1',
    flyoutBackgroundColour: '#111827',
    flyoutForegroundColour: '#e2e8f0',
    flyoutOpacity: 0.98,
    scrollbarColour: '#283347',
    scrollbarOpacity: 0.75,
    insertionMarkerColour: '#94a3b8',
    insertionMarkerOpacity: 0.25,
    cursorColour: '#64748b',
    selectedGlowColour: '#94a3b8',
    selectedGlowOpacity: 0.35,
  },
  fontStyle: {
    family: 'Inter, ui-sans-serif, system-ui, -apple-system, sans-serif',
    weight: '500',
    size: 11,
  },
  blockStyles: {
    events_blocks: {
      colourPrimary: '#2d3852',
      colourSecondary: '#222b40',
      colourTertiary: '#586d99',
      hat: 'cap',
    },
    variables_blocks: {
      colourPrimary: '#592b38',
      colourSecondary: '#44202b',
      colourTertiary: '#964f63',
    },
    math_blocks: {
      colourPrimary: '#1b4b45',
      colourSecondary: '#133834',
      colourTertiary: '#368278',
    },
    logic_blocks: {
      colourPrimary: '#1d3d61',
      colourSecondary: '#152e4a',
      colourTertiary: '#4170a6',
    },
    control_blocks: {
      colourPrimary: '#57411b',
      colourSecondary: '#423113',
      colourTertiary: '#947236',
    },
    output_blocks: {
      colourPrimary: '#3d2c59',
      colourSecondary: '#2e2044',
      colourTertiary: '#7255a1',
    },
  },
  categoryStyles: {
    events_category: { colour: '#586d99' },
    variables_category: { colour: '#964f63' },
    math_category: { colour: '#368278' },
    logic_category: { colour: '#4170a6' },
    control_category: { colour: '#947236' },
    output_category: { colour: '#7255a1' },
  },
});
