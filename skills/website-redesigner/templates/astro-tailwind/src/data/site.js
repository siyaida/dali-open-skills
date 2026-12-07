// All copy in one place. In a real redesign this file is filled from the crawl output
// (redesign/source/pages/*.md) and the brand brief. Keep the owner's facts; only rewrite
// wording with their approval. Orme Construction is a fictional company.

export const site = {
  name: 'Orme Construction',
  legalName: 'Orme Construction SAS',
  tagline: 'Built right.',
  taglineFr: 'Bâtir juste.',
  description:
    'Orme Construction is a general contractor for offices, schools and housing: structural work, renovation and full project delivery.',
  url: 'https://orme-construction.example',
  phone: '+1 555 0102',
  email: 'contact@orme-construction.example',
  address: { street: '12 rue des Exemples', locality: 'Lyon', postalCode: '69000', country: 'FR' },
  nav: [
    { href: '/services/', label: 'Services' },
    { href: '/projects/', label: 'Projects' },
    { href: '/contact/', label: 'Contact' },
  ],
}

export const services = [
  { title: 'Structural work', text: 'Foundations, concrete frames and masonry for buildings up to eight storeys.' },
  { title: 'Renovation', text: 'Occupied-site renovation of offices and schools, phased around the people who use them.' },
  { title: 'Commercial buildings', text: 'Offices, retail and light industrial, from permit drawings to handover.' },
  { title: 'Project delivery', text: 'One contract and one site manager for the whole build, with a weekly written report.' },
]

export const projects = [
  { title: 'Riverside school extension', year: 2025, scope: 'Six classrooms, built during term time', source: '/images/ecole.svg' },
  { title: 'Depot and offices', year: 2024, scope: '2,400 m² steel frame and office wing', source: '/images/depot.svg' },
  { title: 'Housing renovation', year: 2023, scope: '48 flats, insulation and new facades', source: '/images/logements.svg' },
]

export const stats = [
  { value: '38', label: 'years building' },
  { value: '120', label: 'people on staff' },
  { value: '0', label: 'lost-time accidents in 2025' },
]
