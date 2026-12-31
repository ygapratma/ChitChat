import { useEffect, useState, type SVGProps } from "react";
import { continueRender, delayRender } from "remotion";

const Muat = ({ href, ...rest }: SVGProps<SVGImageElement>) => {
  const [tunggu] = useState(() => delayRender(`memuat ${href}`));
  const selesai = () => continueRender(tunggu);
  useEffect(() => selesai, []);
  return <image href={href} {...rest} onLoad={selesai} onError={() => { selesai(); throw new Error(`Gambar tidak ada: ${href}`); }} />;
};

/** `<image>` SVG yang ditunggu selesai dimuat sebelum frame diambil. Remotion hanya menunggu `<Img>`, jadi tanpa ini sebuah frame bisa kehilangan gambarnya. */
export const Gambar = (props: SVGProps<SVGImageElement>) => <Muat key={props.href} {...props} />;
