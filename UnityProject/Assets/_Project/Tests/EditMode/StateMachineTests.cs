using GameAI.AI;
using NUnit.Framework;

namespace GameAI.Tests.EditMode
{
    public class StateMachineTests
    {
        [Test]
        public void Fire_KnownTrigger_ChangesStateAndIncrementsCounter()
        {
            var fsm = new StateMachine<NpcState>(NpcState.Sleeping);
            fsm.AddTransition(NpcState.Sleeping, "wake", NpcState.WakingUp);

            Assert.IsTrue(fsm.Fire("wake"));
            Assert.AreEqual(NpcState.WakingUp, fsm.Current);
            Assert.AreEqual(1, fsm.TransitionCount);
        }

        [Test]
        public void Fire_UnknownTrigger_KeepsState()
        {
            var fsm = new StateMachine<NpcState>(NpcState.WorkingAtShop);
            Assert.IsFalse(fsm.Fire("unknown_trigger"));
            Assert.AreEqual(NpcState.WorkingAtShop, fsm.Current);
            Assert.AreEqual(0, fsm.TransitionCount);
        }

        [Test]
        public void TrySetState_SameState_ReturnsFalseAndDoesNotInvokeEvent()
        {
            var fsm = new StateMachine<NpcState>(NpcState.ShoppingAtMarket);
            int calls = 0;
            fsm.OnTransition += (_, _) => calls++;

            Assert.IsFalse(fsm.TrySetState(NpcState.ShoppingAtMarket, "duplicate"));
            Assert.AreEqual(0, calls);
        }

        [Test]
        public void TrySetState_DifferentState_RecordsReasonAndFiresDetailedEvent()
        {
            var fsm = new StateMachine<NpcState>(NpcState.OpeningShop);
            string capturedReason = null;
            fsm.OnTransitionDetailed += (_, _, r) => capturedReason = r;

            Assert.IsTrue(fsm.TrySetState(NpcState.WorkingAtShop, "arrive:trade_morning"));
            Assert.AreEqual(NpcState.WorkingAtShop, fsm.Current);
            Assert.AreEqual("arrive:trade_morning", fsm.LastTransitionReason);
            Assert.AreEqual("arrive:trade_morning", capturedReason);
        }
    }
}
