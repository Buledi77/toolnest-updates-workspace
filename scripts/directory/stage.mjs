// Mirror only public site files, never research data or hosting credentials.
import { cpSync, readdirSync, rmSync } from 'node:fs'
const root = new URL('../../', import.meta.url)
const output = new URL('./public/', import.meta.url)
rmSync(output, {recursive:true,force:true})
const pages = readdirSync(root).filter(name=>name.endsWith('.html') && name !== 'index.html' && !name.startsWith('google'))
for (const path of [...pages,'assets','tools','authors','category','compare','alternatives','best','goals','directory.css','mark.svg','robots.txt','sitemap.xml','data/tools-v1.json','data/decision-engine-config.json','data/decision-engine-bundle.json']) {
  cpSync(new URL(path,root),new URL(path,output),{recursive:true})
}
