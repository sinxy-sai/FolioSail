import { createApp } from 'vue'
import { productName } from '../package.json'
import App from './App.vue'
import './style.css'
document.title = `${productName} · ${document.title}`
createApp(App).mount('#app')
