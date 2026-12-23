import { mergeAttributes, Node } from '@tiptap/core';
import { VueNodeViewRenderer } from '@tiptap/vue-3';

import DrawioBlockComponent from './DrawioBlockComponent.vue';

declare module '@tiptap/core' {
  interface Commands<ReturnType> {
    drawioBlock: {
      setDrawioBlock: (attrs?: { xml?: string; preview?: string | null }) => ReturnType;
    };
  }
}

export const DrawioBlock = Node.create({
  name: 'drawioBlock',
  group: 'block',
  atom: true,
  draggable: true,

  addAttributes() {
    return {
      xml: {
        default: null,
        parseHTML: (el: HTMLElement) => el.getAttribute('data-drawio-xml'),
        renderHTML: (attributes: Record<string, unknown>) => {
          if (!attributes.xml || typeof attributes.xml !== 'string') return {};
          return { 'data-drawio-xml': attributes.xml };
        },
      },
      /** Preview URL (data: / zq-file: / http) — persist via data-preview for HTML↔PM round-trip */
      preview: {
        default: null,
        parseHTML: (el: HTMLElement) => {
          const data = el.getAttribute('data-preview');
          if (data) return data;
          const img = el.querySelector('img');
          return img?.getAttribute('src') || null;
        },
        renderHTML: (attributes: Record<string, unknown>) => {
          if (!attributes.preview || typeof attributes.preview !== 'string') return {};
          return { 'data-preview': attributes.preview };
        },
      },
    };
  },

  parseHTML() {
    return [{ tag: 'div[data-type="drawio"]' }];
  },

  renderHTML({ HTMLAttributes, node }) {
    const preview = node.attrs.preview;
    const hasPreview = typeof preview === 'string' && preview.length > 0;

    if (hasPreview) {
      return [
        'div',
        mergeAttributes(
          { 'data-type': 'drawio', class: 'drawio-block-node' },
          HTMLAttributes,
        ),
        ['img', { src: preview, alt: 'Diagram', style: 'max-width: 100%; height: auto;' }],
      ];
    }

    return [
      'div',
      mergeAttributes(
        { 'data-type': 'drawio', class: 'drawio-block-node' },
        HTMLAttributes,
      ),
      ['div', { class: 'drawio-block-placeholder' }, 'Diagram'],
    ];
  },

  addNodeView() {
    return VueNodeViewRenderer(DrawioBlockComponent as any);
  },

  addCommands() {
    return {
      setDrawioBlock:
        (attrs = {}) =>
        ({ commands }: { commands: any }) => {
          return commands.insertContent({
            type: this.name,
            attrs,
          });
        },
    };
  },
});

export default DrawioBlock;
