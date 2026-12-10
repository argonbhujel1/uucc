import { Suspense, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Float, MeshDistortMaterial, OrbitControls, Sphere, TorusKnot } from "@react-three/drei";
import { motion } from "framer-motion";
import * as THREE from "three";

const services = [
  ["01", "Software & Platforms", "Purpose-built web applications, business systems and digital products."],
  ["02", "Digital Infrastructure", "Reliable networks, cloud foundations and systems that keep work moving."],
  ["03", "Technology Support", "Practical technical support, maintenance and operational problem-solving."],
  ["04", "Product & Experience Design", "Clear interfaces and thoughtful digital experiences built around people."],
];

function Core() {
  const knot = useRef();
  const shell = useRef();
  useFrame((state, delta) => {
    if (knot.current) { knot.current.rotation.y += delta * 0.12; knot.current.rotation.z += delta * 0.08; }
    if (shell.current) { shell.current.rotation.x -= delta * 0.035; shell.current.rotation.y += delta * 0.05; }
  });
  return <group>
    <Float speed={1.2} rotationIntensity={0.22} floatIntensity={0.45}>
      <TorusKnot ref={knot} args={[1.05, 0.29, 220, 28, 2, 5]}>
        <MeshDistortMaterial color="#86aaff" metalness={0.72} roughness={0.16} distort={0.16} speed={1.6} emissive="#183a84" emissiveIntensity={0.5} />
      </TorusKnot>
    </Float>
    <mesh ref={shell} scale={1.58}>
      <icosahedronGeometry args={[1, 1]} />
      <meshBasicMaterial color="#7fa8ff" wireframe transparent opacity={0.2} />
    </mesh>
    <Sphere args={[2.05, 48, 48]}>
      <meshBasicMaterial color="#6c8fff" wireframe transparent opacity={0.045} />
    </Sphere>
    {Array.from({length: 8}, (_, i) => {
      const a = i * Math.PI / 4;
      return <mesh key={i} position={[Math.cos(a) * 2.18, Math.sin(a * 2) * 0.28, Math.sin(a) * 2.18]}>
        <sphereGeometry args={[0.045, 16, 16]} /><meshBasicMaterial color="#c7d8ff" />
      </mesh>;
    })}
  </group>;
}

function Scene() {
  return <Canvas camera={{position:[0,0,6.5], fov:42}} dpr={[1,1.6]} gl={{antialias:true, alpha:true}}>
    <ambientLight intensity={1.2} /><pointLight position={[4,4,5]} intensity={55} color="#8bb4ff" /><pointLight position={[-4,-2,-3]} intensity={24} color="#7b63ff" />
    <Suspense fallback={null}><Core /></Suspense>
    <OrbitControls enableZoom={false} enablePan={false} autoRotate autoRotateSpeed={0.22} minPolarAngle={Math.PI/2.8} maxPolarAngle={Math.PI/1.8} />
  </Canvas>;
}

const reveal = { hidden:{opacity:0,y:24}, visible:{opacity:1,y:0,transition:{duration:.7,ease:[.2,.7,.2,1]}} };

export default function App() {
  return <div className="site-shell">
    <div className="noise" aria-hidden="true" />
    <header className="header">
      <a className="brand" href="#top" aria-label="UUCC home"><span className="brand-mark">U<span>.</span></span><span className="brand-name">UUCC<small>UNIVERSAL UTILITY & COMPUTING COMPANY</small></span></a>
      <nav><a href="#approach">Approach</a><a href="#services">Capabilities</a><a href="#about">About</a></nav>
      <a className="header-cta" href="mailto:hello@uucc.org.np?subject=Project%20enquiry%20for%20UUCC">Start a conversation <span>↗</span></a>
    </header>

    <main id="top">
      <section className="hero">
        <div className="hero-grid" aria-hidden="true" />
        <div className="hero-copy">
          <motion.p className="eyebrow" initial="hidden" animate="visible" variants={reveal}><i /> TECHNOLOGY · SYSTEMS · DIGITAL PRODUCTS</motion.p>
          <motion.h1 initial="hidden" animate="visible" variants={reveal} transition={{delay:.08}}>Technology,<br/><em>made useful.</em></motion.h1>
          <motion.p className="hero-lead" initial="hidden" animate="visible" variants={reveal} transition={{delay:.16}}>We turn complex technology into clear, dependable tools — from digital products and software to the infrastructure behind them.</motion.p>
          <motion.div className="hero-actions" initial="hidden" animate="visible" variants={reveal} transition={{delay:.24}}><a className="button button-primary" href="#services">Explore what we do <span>↗</span></a><a className="text-link" href="#about">Get to know UUCC <span>↓</span></a></motion.div>
          <div className="hero-foot"><span>INDEPENDENT TECHNOLOGY COMPANY</span><span>BUILD WITH CLARITY <b>✳</b></span></div>
        </div>
        <motion.div className="hero-art" initial={{opacity:0,scale:.92}} animate={{opacity:1,scale:1}} transition={{duration:1.1,delay:.2}}>
          <div className="art-label art-label-top"><span className="live-dot"/> SYSTEM ONLINE <b>01 / CORE</b></div>
          <Scene />
          <div className="art-caption"><span>FIG. 001</span><strong>Connected by design.</strong><span>26° / DIGITAL SPACE</span></div>
          <div className="art-cross cross-one">+</div><div className="art-cross cross-two">+</div>
        </motion.div>
        <div className="scroll-cue"><span /> SCROLL TO EXPLORE</div>
      </section>

      <section className="intro section-wrap" id="about">
        <motion.div className="section-index" variants={reveal} initial="hidden" whileInView="visible" viewport={{once:true}}><span>01 / THE COMPANY</span><div className="index-line"/></motion.div>
        <div className="intro-content"><motion.p className="eyebrow" variants={reveal} initial="hidden" whileInView="visible" viewport={{once:true}}>A PRACTICAL TECHNOLOGY PARTNER</motion.p><motion.h2 variants={reveal} initial="hidden" whileInView="visible" viewport={{once:true}}>Good technology should make things <em>simpler.</em></motion.h2><motion.div className="intro-bottom" variants={reveal} initial="hidden" whileInView="visible" viewport={{once:true}}><p>UUCC is a technology company focused on building useful digital experiences, dependable systems and practical solutions. We bring software, infrastructure and design together to help people and organisations move forward.</p><a className="round-link" href="#about" aria-label="Read about UUCC">↗</a></motion.div></div>
      </section>

      <section className="services-section" id="services"><div className="section-wrap">
        <div className="services-heading"><div><p className="eyebrow">02 / WHAT WE DO</p><h2>Capabilities built<br/><em>around outcomes.</em></h2></div><p>From the first sketch to the systems running behind the scenes, we focus on the details that make technology work in the real world.</p></div>
        <div className="service-list">{services.map(([n,t,d],i)=><motion.a className="service-row" href="/services/" key={n} initial={{opacity:0,y:18}} whileInView={{opacity:1,y:0}} viewport={{once:true,amount:.3}} transition={{duration:.55,delay:i*.07}}><span className="service-number">{n}</span><h3>{t}</h3><p>{d}</p><span className="service-arrow">↗</span></motion.a>)}</div>
      </div></section>

      <section className="approach section-wrap" id="approach"><div className="section-index"><span>03 / OUR APPROACH</span><div className="index-line"/></div><div className="approach-grid"><div><p className="eyebrow">LESS NOISE. MORE PURPOSE.</p><h2>Thoughtful by nature.<br/><em>Reliable by design.</em></h2></div><div className="principles"><article><span>01</span><div><h3>Understand first</h3><p>We start with the real problem, not a favourite technology or a template.</p></div></article><article><span>02</span><div><h3>Build with intention</h3><p>Every decision should make the product clearer, faster or more dependable.</p></div></article><article><span>03</span><div><h3>Stay accountable</h3><p>We value honest communication, practical delivery and long-term thinking.</p></div></article></div></div></section>

      <section className="contact-band" id="contact"><div className="section-wrap contact-inner"><p className="eyebrow">HAVE A CHALLENGE IN MIND?</p><h2>Let's make technology<br/><em>work for you.</em></h2><a className="button button-light" href="/contact/">Talk to our team <span>↗</span></a></div><div className="contact-orbit" aria-hidden="true"/></section>
    </main>
    <footer className="footer"><div className="footer-main"><a className="brand" href="#top"><span className="brand-mark">U<span>.</span></span><span className="brand-name">UUCC<small>UNIVERSAL UTILITY & COMPUTING COMPANY</small></span></a><p>Practical technology services,<br/>digital infrastructure and software.</p><a className="footer-contact" href="mailto:hello@uucc.org.np">hello@uucc.org.np ↗</a></div><div className="footer-bottom"><span>© {new Date().getFullYear()} UUCC. ALL RIGHTS RESERVED.</span><span>BUILT WITH PURPOSE <b>✳</b></span><a href="https://admin.uucc.org.np/">ADMIN</a></div></footer>
  </div>;
}
