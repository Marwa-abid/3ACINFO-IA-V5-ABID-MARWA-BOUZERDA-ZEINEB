import { useEffect, useState } from 'react';

const CITY_PHOTOS = {
  marrakech: '/photos/marrakech.jpg',
  marrakesh: '/photos/marrakech.jpg',
  fes: '/photos/fes.jpg',
  fez: '/photos/fes.jpg',
  tanger: '/photos/tanger.jpg',
  tangier: '/photos/tanger.jpg',
  agadir: '/photos/agadir.jpg',
  chefchaouen: '/photos/chefchaouen.jpg',
  casablanca: '/photos/casablanca.jpg',
  lisbonne: '/photos/lisbonne.jpg',
  lisbon: '/photos/lisbonne.jpg',
  paris: '/photos/paris.jpg',
  istanbul: '/photos/istanbul.jpg',
  barcelone: '/photos/barcelone.jpg',
  barcelona: '/photos/barcelone.jpg',
  rome: '/photos/rome.jpg',
  dubai: '/photos/dubai.jpg',
  tokyo: '/photos/tokyo.jpg',
  'new york': '/photos/new_york.jpg',
  londres: '/photos/londres.jpg',
  london: '/photos/londres.jpg',
  bali: '/photos/bali.jpg',
  cairo: '/photos/cairo.jpg',
  'le caire': '/photos/cairo.jpg',
  athens: '/photos/athens.jpg',
  athenes: '/photos/athens.jpg',
  madrid: '/photos/madrid.jpg',
  berlin: '/photos/berlin.jpg',
  bangkok: '/photos/bangkok.jpg',
  rio: '/photos/rio.jpg',
  sydney: '/photos/sydney.jpg',
  toronto: '/photos/toronto.jpg',
  seoul: '/photos/seoul.jpg',
};

const COUNTRY_PHOTOS = {
  morocco: '/photos/marrakech.jpg',
  maroc: '/photos/marrakech.jpg',
  france: '/photos/paris.jpg',
  portugal: '/photos/lisbonne.jpg',
  turkey: '/photos/istanbul.jpg',
  turquie: '/photos/istanbul.jpg',
  spain: '/photos/barcelone.jpg',
  espagne: '/photos/barcelone.jpg',
  italy: '/photos/rome.jpg',
  italie: '/photos/rome.jpg',
  'united arab emirates': '/photos/dubai.jpg',
  japan: '/photos/tokyo.jpg',
  japon: '/photos/tokyo.jpg',
  'united states': '/photos/new_york.jpg',
  'united kingdom': '/photos/londres.jpg',
  indonesia: '/photos/bali.jpg',
  egypt: '/photos/cairo.jpg',
  greece: '/photos/athens.jpg',
  thailand: '/photos/bangkok.jpg',
  brazil: '/photos/rio.jpg',
  australia: '/photos/sydney.jpg',
  canada: '/photos/toronto.jpg',
  'south korea': '/photos/seoul.jpg',
  switzerland: '/photos/switzerland.jpg',
  germany: '/photos/berlin.jpg',
  india: '/photos/india.jpg',
  china: '/photos/china.jpg',
  mexico: '/photos/mexico.jpg',
  tunisia: '/photos/tunisia.jpg',
  algeria: '/photos/algeria.jpg',
  belgium: '/photos/belgium.jpg',
  netherlands: '/photos/netherlands.jpg',
  austria: '/photos/austria.jpg',
  russia: '/photos/russia.jpg',
  vietnam: '/photos/vietnam.jpg',
  'south africa': '/photos/south_africa.jpg',
  kenya: '/photos/kenya.jpg',
  peru: '/photos/peru.jpg',
  norway: '/photos/norway.jpg',
};

const norm = (s) =>
  (s || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase();

const MEM_CACHE = new Map();
let wikiQueue = Promise.resolve();

function readStorageCache(key) {
  try {
    return localStorage.getItem('mz_photo_v2_' + key) || '';
  } catch {
    return '';
  }
}

function writeStorageCache(key, val) {
  try {
    localStorage.setItem('mz_photo_v2_' + key, val);
  } catch {
    // ignore
  }
}

function isRealPhoto(url) {
  return Boolean(url) && !/\.svg(\?|$|\.png)/i.test(url) && !/Flag_of_|Coat_of_arms|location_map/i.test(url);
}

function enqueueWikiThumb(slug) {
  const run = async () => {
    try {
      const r = await fetch(`https://en.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(slug)}`);
      if (!r.ok) return '';
      const d = await r.json();
      const src = d?.thumbnail?.source || '';
      return isRealPhoto(src) ? src : '';
    } catch {
      return '';
    }
  };
  const task = wikiQueue.then(async () => {
    const res = await run();
    await new Promise((resDelay) => setTimeout(resDelay, 120));
    return res;
  });
  wikiQueue = task.catch(() => '');
  return task;
}

export function getKnownPhoto(city, country) {
  const cKey = norm(city);
  const coKey = norm(country);
  if (CITY_PHOTOS[cKey]) return CITY_PHOTOS[cKey];
  if (COUNTRY_PHOTOS[coKey]) return COUNTRY_PHOTOS[coKey];
  return '';
}

export const KNOWN_DESTINATION_NAMES = [
  'Marrakech', 'Fès', 'Paris', 'Tokyo', 'Casablanca', 'Chefchaouen',
  'Lisbonne', 'Istanbul', 'Barcelone', 'Rome', 'Dubai', 'Tanger', 'Agadir',
];

export function DestinationPhoto({ city, country, alt, className = '' }) {
  const immediate = getKnownPhoto(city, country);
  const cacheKey = norm(city || country);
  const [src, setSrc] = useState(() => immediate || MEM_CACHE.get(cacheKey) || readStorageCache(cacheKey));
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setFailed(false);
    const known = getKnownPhoto(city, country);
    if (known) {
      setSrc(known);
      return;
    }
    const cached = MEM_CACHE.get(cacheKey) || readStorageCache(cacheKey);
    if (cached) {
      setSrc(cached);
      return;
    }
    let alive = true;
    (async () => {
      const candidates = [city, country ? `Tourism in ${country}` : '', country].filter(Boolean);
      for (const term of candidates) {
        const url = await enqueueWikiThumb(term);
        if (url) {
          MEM_CACHE.set(cacheKey, url);
          writeStorageCache(cacheKey, url);
          if (alive) setSrc(url);
          return;
        }
      }
    })();
    return () => {
      alive = false;
    };
  }, [city, country, cacheKey]);

  const label = alt || city || country || 'Destination';
  const hue = (cacheKey.split('').reduce((a, ch) => a + ch.charCodeAt(0), 0) * 37) % 360;

  if (!src || failed) {
    return (
      <div
        className={`photo-fallback ${className}`}
        style={{
          background: `linear-gradient(135deg, hsl(${hue}, 65%, 36%), hsl(${(hue + 48) % 360}, 70%, 52%))`,
        }}
        role="img"
        aria-label={label}
      >
        <svg viewBox="0 0 120 70" aria-hidden="true">
          <path
            d="M0 70 L0 48 L18 36 L34 45 L55 24 L76 42 L95 29 L120 46 L120 70 Z"
            fill="rgba(255,255,255,0.2)"
          />
          <circle cx="92" cy="18" r="8" fill="rgba(255,255,255,0.35)" />
        </svg>
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={label}
      className={className}
      loading="lazy"
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
    />
  );
}
