/**
 * Complete OpenAI function calling example with ShopSavvy tools.
 *
 * Requires:
 *   SHOPSAVVY_API_KEY - Get one at shopsavvy.com/data
 *   OPENAI_API_KEY - Your OpenAI API key
 *
 * Usage:
 *   npm install openai @shopsavvy/sdk
 *   npx tsx examples/example_typescript.ts
 */

import OpenAI from 'openai'
import { ShopSavvyDataAPI } from '@shopsavvy/sdk'
import { readFileSync, readdirSync } from 'fs'
import { join } from 'path'

const openai = new OpenAI()
const api = new ShopSavvyDataAPI({ apiKey: process.env.SHOPSAVVY_API_KEY! })

function loadSchemas(): OpenAI.ChatCompletionTool[] {
  const schemasDir = join(__dirname, '..', 'schemas')
  const files = readdirSync(schemasDir).filter((f) => f.endsWith('.json'))
  return files.map((file) => {
    const schema = JSON.parse(readFileSync(join(schemasDir, file), 'utf-8'))
    return { type: 'function' as const, function: schema }
  })
}

async function handleToolCall(name: string, args: Record<string, unknown>): Promise<string> {
  switch (name) {
    case 'search_products': {
      const result = await api.searchProducts(args.query as string, {
        limit: (args.limit as number) || 10,
      })
      const products = result.data.map((p) => ({
        title: p.title,
        brand: p.brand,
        asin: p.amazon,
        shopsavvy_id: p.shopsavvy,
      }))
      return JSON.stringify(products)
    }
    case 'get_offers': {
      const result = await api.getCurrentOffers(args.identifier as string, {
        retailer: args.retailer as string | undefined,
      })
      const offers = result.data.flatMap((product) =>
        (product.offers || []).map((o) => ({
          retailer: o.retailer,
          price: o.price,
          currency: o.currency,
          availability: o.availability,
          url: o.URL,
        }))
      )
      return JSON.stringify(offers)
    }
    case 'get_price_history': {
      const result = await api.getPriceHistory(
        args.identifier as string,
        args.start_date as string,
        args.end_date as string,
        { retailer: args.retailer as string | undefined }
      )
      return JSON.stringify(result.data)
    }
    case 'get_deals': {
      const result = await api.getDeals({
        sort: args.sort as 'hot' | 'new' | 'top-hour' | 'top-day' | 'top-week' | undefined,
        limit: args.limit as number | undefined,
        category: args.category as string | undefined,
        retailer: args.retailer as string | undefined,
      })
      const deals = (result.deals || []).map((d) => ({
        title: d.title,
        grade: `${d.grade?.letter}${d.grade?.suffix || ''}`,
        price: d.pricing?.current,
        retailer: d.retailer?.name,
        url: d.url,
      }))
      return JSON.stringify(deals)
    }
    default:
      return JSON.stringify({ error: `Unknown function: ${name}` })
  }
}

async function main() {
  const tools = loadSchemas()
  const messages: OpenAI.ChatCompletionMessageParam[] = [
    { role: 'user', content: 'Find the best price for Sony WH-1000XM5 headphones' },
  ]

  console.log('User: Find the best price for Sony WH-1000XM5 headphones\n')

  while (true) {
    const response = await openai.chat.completions.create({
      model: 'gpt-4o',
      messages,
      tools,
    })

    const choice = response.choices[0]

    if (choice.finish_reason === 'stop') {
      console.log(`Assistant: ${choice.message.content}`)
      break
    }

    if (choice.message.tool_calls) {
      messages.push(choice.message)

      for (const toolCall of choice.message.tool_calls) {
        const fnName = toolCall.function.name
        const fnArgs = JSON.parse(toolCall.function.arguments)
        console.log(`  [Tool call] ${fnName}(${JSON.stringify(fnArgs)})`)

        const result = await handleToolCall(fnName, fnArgs)
        messages.push({
          role: 'tool',
          tool_call_id: toolCall.id,
          content: result,
        })
      }
    } else {
      console.log(`Assistant: ${choice.message.content}`)
      break
    }
  }
}

main().catch(console.error)
