import { forwardRef, useEffect, useImperativeHandle, useRef } from 'react';
import * as Blockly from 'blockly';
import type { Diagnostic } from '../api/compilerApi';
import { registerCustomBlocks } from '../blockly/blocks';
import { OBSIDIAN_THEME } from '../blockly/theme';
import { TOOLBOX_CONFIG } from '../blockly/toolbox';

export interface BlocklyWorkspaceHandle {
  loadWorkspace: (json: Record<string, unknown>) => void;
  clearWorkspace: () => void;
  getWorkspaceJson: () => Record<string, unknown>;
  focusBlock: (blockId: string) => void;
}

interface BlocklyWorkspaceProps {
  initialWorkspace: Record<string, unknown>;
  diagnostics: Diagnostic[];
  onWorkspaceChange?: (json: Record<string, unknown>) => void;
}

export const BlocklyWorkspace = forwardRef<BlocklyWorkspaceHandle, BlocklyWorkspaceProps>(
  function BlocklyWorkspace({ initialWorkspace, diagnostics, onWorkspaceChange }, ref) {
    const containerRef = useRef<HTMLDivElement | null>(null);
    const workspaceRef = useRef<Blockly.WorkspaceSvg | null>(null);
    const onChangeRef = useRef(onWorkspaceChange);
    onChangeRef.current = onWorkspaceChange;

    useEffect(() => {
      const container = containerRef.current;
      if (!container) return;
      registerCustomBlocks();

      const workspace = Blockly.inject(container, {
        toolbox: TOOLBOX_CONFIG,
        renderer: 'thrasos',
        theme: OBSIDIAN_THEME,
        grid: {
          spacing: 24,
          length: 2,
          colour: '#1e293b',
          snap: true,
        },
        zoom: {
          controls: true,
          wheel: true,
          startScale: 0.95,
          maxScale: 2,
          minScale: 0.4,
          scaleSpeed: 1.1,
        },
        trashcan: true,
        move: {
          scrollbars: true,
          drag: true,
          wheel: true,
        },
      });

      workspaceRef.current = workspace;
      Blockly.serialization.workspaces.load(initialWorkspace, workspace);

      const handleChange = (event: Blockly.Events.Abstract) => {
        if (event.isUiEvent) return;
        if (onChangeRef.current) {
          const json = Blockly.serialization.workspaces.save(workspace) as Record<string, unknown>;
          onChangeRef.current(json);
        }
      };

      workspace.addChangeListener(handleChange);

      const resizeObserver = new ResizeObserver(() => {
        Blockly.svgResize(workspace);
      });
      resizeObserver.observe(container);

      return () => {
        resizeObserver.disconnect();
        workspace.removeChangeListener(handleChange);
        workspace.dispose();
        workspaceRef.current = null;
      };
      // initialWorkspace is loaded on mount; subsequent loads go through imperative handle
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    useEffect(() => {
      const workspace = workspaceRef.current;
      if (!workspace) return;

      for (const block of workspace.getAllBlocks(false)) {
        block.setWarningText(null);
      }

      const grouped = new Map<string, string[]>();
      for (const diag of diagnostics) {
        if (!diag.block_id) continue;
        const prefix = diag.severity === 'error' ? `[${diag.stage}]` : `[${diag.stage} warning]`;
        const list = grouped.get(diag.block_id) ?? [];
        list.push(`${prefix} ${diag.message}`);
        grouped.set(diag.block_id, list);
      }

      for (const [blockId, messages] of grouped.entries()) {
        const block = workspace.getBlockById(blockId);
        if (block) {
          block.setWarningText(messages.join('\n'));
        }
      }
    }, [diagnostics]);

    useImperativeHandle(ref, () => ({
      loadWorkspace(json: Record<string, unknown>) {
        const workspace = workspaceRef.current;
        if (!workspace) return;
        Blockly.Events.disable();
        try {
          workspace.clear();
          Blockly.serialization.workspaces.load(json, workspace);
        } finally {
          Blockly.Events.enable();
        }
        workspace.scrollCenter();
      },
      clearWorkspace() {
        const workspace = workspaceRef.current;
        if (!workspace) return;
        Blockly.Events.disable();
        try {
          workspace.clear();
          const startBlock = workspace.newBlock('program_start');
          startBlock.initSvg();
          startBlock.render();
          startBlock.moveBy(40, 30);
        } finally {
          Blockly.Events.enable();
        }
      },
      getWorkspaceJson() {
        const workspace = workspaceRef.current;
        if (!workspace) return {};
        return Blockly.serialization.workspaces.save(workspace) as Record<string, unknown>;
      },
      focusBlock(blockId: string) {
        const workspace = workspaceRef.current;
        if (!workspace) return;
        const block = workspace.getBlockById(blockId);
        if (!block) return;
        workspace.centerOnBlock(blockId);
        Blockly.common.setSelected(block);
      },
    }));

    return <div ref={containerRef} className="h-full w-full" />;
  },
);
