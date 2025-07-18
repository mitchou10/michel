<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
// import { health, sendMessage } from '@/api/michat'
import Form from './Form.vue'
import Loader from './Loader.vue'
import WriterText from './TypeWriterText.vue'

const opened: boolean = ref(false)
const isAlert = ref(false)
const newMessage = ref('')
const messages = ref([])
const isLoading = ref(false)
const conversationId = ref<string | null>(null)
const messagesContainer = ref<HTMLElement | null>(null)

onMounted(async () => {
  try {
    // await health()
  }
  catch (error) {
    console.error('Erreur lors de l\'appel de santé:', error)
  }
})

// watch(opened, (newVal) => {
//   // if (newVal) {
//   //   if (!messages.value.find(msg => msg.id === 'welcome-message')) {
//   //     messages.value.push({
//   //       id: 'welcome-message',
//   //       text: 'Bienvenue sur le portail MIrAI ! En quoi puis-je vous aider ?',
//   //       sender: 'bot',
//   //       timestamp: new Date().toLocaleTimeString()
//   //     })
//   //   }
//   // }
//   // else {
//   //   messages.value = []
//   //   newMessage.value = ''
//   //   conversationId.value = null
//   // }
// })

// watch(messages, () => {
//   nextTick(() => {
//     if (messagesContainer.value) {
//       messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
//     }
//   })
// })

async function submitMessage (event: Event) {
  event.preventDefault()
  isLoading.value = true
  const content = newMessage.value.trim()
  if (!content) { return }

  // await sendMessage(content)

  // Ajoute le message de l'utilisateur
  // messages.value.push({
  //   id: `msg-${Date.now()}`,
  //   text: content,
  //   sender: 'user',
  //   timestamp: new Date().toLocaleTimeString()
  // })

  try {
    // const response = await sendMessage(content, conversationId.value)

    // Ajoute le message du bot à la conversation (en supposant que l'API renvoie la réponse dans "content")
    // if (response && response.content) {
    //   messages.value.push({
    //     id: `msg-${Date.now() + 1}`,
    //     text: response.content,
    //     sender: 'bot',
    //     timestamp: new Date().toLocaleTimeString()
    //   })

    //   if (!conversationId.value && response.conversation_id) {
    //     conversationId.value = response.conversation_id
    //   }

    //   console.log(messages.value)
    // }
    // else {
    //   console.error('La réponse de l\'API ne contient pas de \'content\'', response)
    // }
  }
  catch (error) {
    console.error('Erreur lors de l\'envoi du message:', error)
  }
  finally {
    isLoading.value = false
    newMessage.value = ''
  }
}

function scrollToBottom () {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}
</script>

<template>
  <button
    class="chatBtn"
    @click="opened = true"
  >
    <svg
      height="1.6em"
      fill="white"
      xml:space="preserve"
      viewBox="0 0 1000 1000"
      y="0px"
      x="0px"
      version="1.1"
    >
      <path d="M881.1,720.5H434.7L173.3,941V720.5h-54.4C58.8,720.5,10,671.1,10,610.2v-441C10,108.4,58.8,59,118.9,59h762.2C941.2,59,990,108.4,990,169.3v441C990,671.1,941.2,720.5,881.1,720.5L881.1,720.5z M935.6,169.3c0-30.4-24.4-55.2-54.5-55.2H118.9c-30.1,0-54.5,24.7-54.5,55.2v441c0,30.4,24.4,55.1,54.5,55.1h54.4h54.4v110.3l163.3-110.2H500h381.1c30.1,0,54.5-24.7,54.5-55.1V169.3L935.6,169.3z M717.8,444.8c-30.1,0-54.4-24.7-54.4-55.1c0-30.4,24.3-55.2,54.4-55.2c30.1,0,54.5,24.7,54.5,55.2C772.2,420.2,747.8,444.8,717.8,444.8L717.8,444.8z M500,444.8c-30.1,0-54.4-24.7-54.4-55.1c0-30.4,24.3-55.2,54.4-55.2c30.1,0,54.4,24.7,54.4,55.2C554.4,420.2,530.1,444.8,500,444.8L500,444.8z M282.2,444.8c-30.1,0-54.5-24.7-54.5-55.1c0-30.4,24.4-55.2,54.5-55.2c30.1,0,54.4,24.7,54.4,55.2C336.7,420.2,312.3,444.8,282.2,444.8L282.2,444.8z" />
    </svg>
    <span class="tooltip">MIChat</span>
  </button>
  <DsfrModal
    v-model:opened="opened"
    :is-alert="isAlert"
    @close="opened = false"
  >
    <template #default>
      <div class="card-container h-[500px] flex flex-col">
        <!--
        <div class="card-header sticky top-0 bg-white z-10 px-4 border-b flex items-center">
          <img class="rounded-lg h-10 mr-4" src="/favicon-32x32.png" alt="">
          <div class="text-chat font-extrabold">MIchat</div>
        </div>
        -->

        <div
          ref="messagesContainer"
          class="messages-container flex-grow overflow-y-auto p-4 space-y-2"
        >
          <div
            v-for="message in messages"
            :key="message.id"
            class="message-box"
            :class="message.sender"
          >
            <div
              v-if="message.sender === 'bot'"
              class="flex"
            >
              <img
                class="rounded-full h-8"
                src="/favicon-32x32.png"
                alt=""
              >
              <div class="flex flex-col ml-2">
                <span class="font-medium text-lg">MIchat</span>
                <WriterText
                  :text="message.text"
                  @updated="scrollToBottom"
                />
                <small>{{ message.timestamp }}</small>
              </div>
            </div>
            <div v-else>
              <p>{{ message.text }}</p>
              <small>{{ message.timestamp }}</small>
            </div>
          </div>

          <div
            v-if="isLoading"
            class="relative flex w-64 animate-pulse gap-2 p-4"
          >
            <div class="h-12 w-12 rounded-full bg-slate-400" />
            <div class="flex-1">
              <div class="mb-1 h-5 w-3/5 rounded-lg bg-slate-400 text-lg" />
              <div class="h-5 w-[90%] rounded-lg bg-slate-400 text-sm" />
            </div>
            <div class="absolute bottom-5 right-0 h-4 w-4 rounded-full bg-slate-400" />
          </div>
        </div>

        <div class="message-input sticky bottom-0 bg-white z-10 px-4 py-3 border-t">
          <form @submit.prevent="submitMessage">
            <DsfrInput
              v-model="newMessage"
              label="Votre message"
              name="message"
              :is-textarea="true"
            />
            <div class="w-full mt-4">
              <DsfrButton
                class="submit-btn"
                size="lg"
                label="Envoyer"
                icon="fr-icon-send-plane-fill"
                icon-right
                :disabled="isLoading"
              />
            </div>
          </form>
        </div>
      </div>
    </template>
  </DsfrModal>
</template>

<style scoped>
.chatBtn {
  width: 55px;
  height: 55px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: none;
  background-color: #000091;
  background-image: linear-gradient(147deg, #000091, #c1c1fb,#2323ff);
  cursor: pointer;
  padding-top: 3px;
  box-shadow: 5px 5px 10px rgba(0, 0, 0, 0.164);
  position: relative;
  background-size: 300%;
  background-position: left;
  transition-duration: 1s;
}

.tooltip {
  position: absolute;
  top: -40px;
  opacity: 0;
  background-color: #000091;
  color: white;
  padding: 5px 10px;
  border-radius: 5px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition-duration: .5s;
  pointer-events: none;
  letter-spacing: 0.5px;
}

.chatBtn:hover .tooltip {
  opacity: 1;
  transition-duration: .5s;
}

.chatBtn:hover {
  background-position: right;
  transition-duration: 1s;
}

.card-container {
  background-color: #fff;
  border-radius: 10px;
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  align-items: center;
  padding-bottom: 10px;
  border-bottom: 1px solid #ccc;
}

.card-header .text-chat {
  color: black;
  margin: 0;
  font-size: 20px;
}

.card-body {
  flex: 1;
  overflow-y: auto;
}

.messages-container {
  padding: 15px;
  display: flex;
  flex-direction: column;
}

.message-box {
  padding: 10px;
  margin-bottom: 5px;
  border-radius: 10px;
  font-size: 13px;
}

.message-box.left {
  background-color: #f1f1f1;
  color: black;
  font-size: 13px;
  width: 90%;
  align-self: flex-start;
}

.message-box.right {
  background-color: #000091;
  color: #fff;
  font-size: 13px;
  width: 90%;
  align-self: flex-end;
}

.message-box.user {
  background-color: #000091;
  color: #fff;
  width: 90%;
  align-self: flex-end;
}
.message-box.bot {
  background-color: #f1f1f1;
  color: black;
  width: 90%;
  align-self: flex-start;
}

.message-input {
  padding: 5px;
  border-top: 1px solid #ccc;
}

.message-input .message-send {
  width: 100%;
  padding: 10px;
  border: none;
  border-radius: 10px;
  resize: none;
}

.message-input .button-send {
  background-color: #333;
  color: #fff;
  padding: 10px 20px;
  border: none;
  cursor: pointer;
  margin-left: 10px;
  border-radius: 10px;
  font-size: 13px;
}

.message-input .button-send:hover {
  background-color: #f1f1f1;
  color: #333;
}

.submit-btn {
  width: 100%;
  display: flex;
  justify-content: center;
}
</style>
