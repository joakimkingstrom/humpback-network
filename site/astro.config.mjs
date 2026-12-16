// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { specSidebar } from './scripts/spec.mjs';

// The Humpback network's site: the specification, as written in this repository's spec/
// folder (scripts/pages.mjs makes the pages from it on every build).
export default defineConfig({
	site: 'https://humpback.network',
	integrations: [
		starlight({
			title: 'The Humpback network',
			description: 'How the servers of the Humpback network talk to each other, written down so that any software can take part.',
			logo: {
				dark: './src/assets/humpback-network-oneline-dark.svg',
				light: './src/assets/humpback-network-oneline-light.svg',
				replacesTitle: true,
			},
			favicon: '/favicon.svg',
			customCss: ['./src/styles/network.css'],
			expressiveCode: { defaultProps: { wrap: true } },
			social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/joakimkingstrom/humpback-network' }],
			sidebar: [
				{ label: 'How the network works', slug: 'how-it-works' },
				{ label: 'The specification', items: specSidebar() },
				{ label: 'About this specification', slug: 'about' },
			],
		}),
	],
});
