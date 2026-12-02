/*
 * Copyright (C) 2016+ AzerothCore <www.azerothcore.org>, released under GNU AGPL v3 license.
 */

#include "SubclassRules.h"
#include <gtest/gtest.h>

using namespace Subclass;

namespace
{
std::vector<Pair> const FemaleOgres = { { 53, GenderMaskFemale, 0, 0, 0 } };
Character const FemaleOgreBarbarian = { 53, 1, 12, 80 };
Character const MaleOgreBarbarian = { 53, 0, 12, 80 };
Character const FemaleHumanBarbarian = { 1, 1, 12, 80 };
Choice const NecromancerDeath = { 23, 34 };
}

TEST(Subclass, OnlyTheConfiguredRaceAndGenderAreEligible)
{
    EXPECT_TRUE(IsEligible(FemaleOgres, FemaleOgreBarbarian));
    EXPECT_FALSE(IsEligible(FemaleOgres, MaleOgreBarbarian));
    EXPECT_FALSE(IsEligible(FemaleOgres, FemaleHumanBarbarian));
    EXPECT_FALSE(IsEligible({}, FemaleOgreBarbarian));
    EXPECT_FALSE(GenderMatches(GenderMaskMale | GenderMaskFemale, 2));
}

TEST(Subclass, TheSubclassMustBeAnotherAllowedClass)
{
    EXPECT_TRUE(AllowsSubclass(FemaleOgres, FemaleOgreBarbarian, 23, 34));
    EXPECT_FALSE(AllowsSubclass(FemaleOgres, FemaleOgreBarbarian, 12, 2));
    EXPECT_FALSE(AllowsSubclass(FemaleOgres, FemaleOgreBarbarian, 0, 34));
    EXPECT_FALSE(AllowsSubclass(FemaleOgres, MaleOgreBarbarian, 23, 34));
    std::vector<Pair> const deathOnly = { { 53, GenderMaskFemale, 12, 23, 34 } };
    EXPECT_TRUE(AllowsSubclass(deathOnly, FemaleOgreBarbarian, 23, 34));
    EXPECT_FALSE(AllowsSubclass(deathOnly, FemaleOgreBarbarian, 23, 35));
    EXPECT_FALSE(AllowsSubclass(deathOnly, FemaleOgreBarbarian, 24, 34));
}

TEST(Subclass, BorrowedTreesAreTheClassTreeAndTheChosenSpecialization)
{
    std::vector<Tree> const trees = { { 23, 0 }, { 23, 34 } };
    EXPECT_EQ(BorrowedTrees(NecromancerDeath, true), trees);
    EXPECT_TRUE(BorrowedTrees({ 23, 0 }, true).empty());
    EXPECT_TRUE(BorrowedTrees({}, true).empty());
}

TEST(Subclass, ClassesWithoutAClassTreeLendAllTheirSpecializations)
{
    std::vector<std::uint16_t> const mageSpecs = { 86, 87, 88 };
    std::vector<Tree> const arcaneFireFrost = { { 108, 86 }, { 108, 87 }, { 108, 88 } };
    EXPECT_EQ(BorrowedTrees({ 108, 86 }, false, mageSpecs), arcaneFireFrost);
    EXPECT_EQ(BorrowedTrees({ 108, 88 }, false, mageSpecs), arcaneFireFrost);
    EXPECT_EQ(OpenTrees(Settings{}, FemaleOgres, FemaleOgreBarbarian, { 108, 86 }, false, mageSpecs),
        arcaneFireFrost);
    EXPECT_TRUE(BorrowedTrees({ 108, 86 }, false).empty());
    EXPECT_TRUE(BorrowedTrees({ 108, 0 }, false, mageSpecs).empty());
    std::vector<Pair> const fireOnly = { { 53, GenderMaskFemale, 0, 108, 86 } };
    EXPECT_TRUE(OpenTrees(Settings{}, fireOnly, FemaleOgreBarbarian, { 108, 87 }, false, mageSpecs).empty());
}

TEST(Subclass, ABorrowedClassWithoutAClassTreeTurnsItsClassPointsIntoSpecializationPoints)
{
    Settings settings;
    std::uint32_t classPoints = 36;
    std::uint32_t specializationPoints = 35;
    AddBonusPoints(settings, false, classPoints, specializationPoints);
    EXPECT_EQ(classPoints, 36u);
    EXPECT_EQ(specializationPoints, 106u);
    classPoints = 36;
    specializationPoints = 35;
    AddBonusPoints(settings, true, classPoints, specializationPoints);
    EXPECT_EQ(classPoints, 72u);
    EXPECT_EQ(specializationPoints, 70u);
}

TEST(Subclass, TreesOpenOnlyWhenCompleteEligibleAndLevelled)
{
    Settings settings;
    EXPECT_EQ(OpenTrees(settings, FemaleOgres, FemaleOgreBarbarian, NecromancerDeath, true),
        BorrowedTrees(NecromancerDeath, true));
    EXPECT_TRUE(OpenTrees(settings, FemaleOgres, MaleOgreBarbarian, NecromancerDeath, true).empty());
    EXPECT_TRUE(OpenTrees(settings, FemaleOgres, { 53, 1, 12, 19 }, NecromancerDeath, true).empty());
    EXPECT_FALSE(OpenTrees(settings, FemaleOgres, { 53, 1, 12, 20 }, NecromancerDeath, true).empty());
    EXPECT_TRUE(OpenTrees(settings, FemaleOgres, { 53, 1, 23, 80 }, NecromancerDeath, true).empty());
    EXPECT_TRUE(OpenTrees(settings, FemaleOgres, FemaleOgreBarbarian, {}, true).empty());
    settings.Enabled = false;
    EXPECT_TRUE(OpenTrees(settings, FemaleOgres, FemaleOgreBarbarian, NecromancerDeath, true).empty());
}

TEST(Subclass, BonusPointsFollowTheConfiguredPercentage)
{
    Settings settings;
    EXPECT_EQ(BonusPoints(settings, 36), 36u);
    settings.BorrowedPointsPercent = 50;
    EXPECT_EQ(BonusPoints(settings, 35), 17u);
    settings.BorrowedPointsPercent = 0;
    EXPECT_EQ(BonusPoints(settings, 36), 0u);
    settings.BorrowedPointsPercent = UINT32_MAX;
    EXPECT_EQ(BonusPoints(settings, UINT32_MAX), UINT32_MAX);
}

TEST(Subclass, TrimmingDropsChoicesTheCharacterNoLongerQualifiesFor)
{
    EXPECT_EQ(Trimmed(FemaleOgres, FemaleOgreBarbarian, NecromancerDeath), NecromancerDeath);
    EXPECT_TRUE(Trimmed(FemaleOgres, MaleOgreBarbarian, NecromancerDeath).Empty());
    std::vector<Pair> const pyromancyOnly = { { 53, GenderMaskFemale, 0, 24, 0 } };
    EXPECT_TRUE(Trimmed(pyromancyOnly, FemaleOgreBarbarian, NecromancerDeath).Empty());
    EXPECT_TRUE(Trimmed(FemaleOgres, FemaleOgreBarbarian, { 23, 0 }).Empty());
}

TEST(Subclass, TheSecondHeadOffersTheQuestOnceToAnEligibleUndecidedCharacter)
{
    Settings settings;
    EXPECT_TRUE(OffersQuest(settings, FemaleOgres, { 53, 1, 12, 20 }, {}, 0, true));
    EXPECT_FALSE(OffersQuest(settings, FemaleOgres, { 53, 1, 12, 19 }, {}, 0, true));
    EXPECT_FALSE(OffersQuest(settings, FemaleOgres, MaleOgreBarbarian, {}, 0, true));
    EXPECT_FALSE(OffersQuest(settings, FemaleOgres, FemaleOgreBarbarian, NecromancerDeath, 0, true));
    EXPECT_FALSE(OffersQuest(settings, FemaleOgres, FemaleOgreBarbarian, {}, 1, true));
    EXPECT_FALSE(OffersQuest(settings, FemaleOgres, FemaleOgreBarbarian, {}, 0, false));
    settings.Enabled = false;
    EXPECT_FALSE(OffersQuest(settings, FemaleOgres, FemaleOgreBarbarian, {}, 0, true));
}

TEST(Subclass, BooksDropOnlyAfterTheFirstQuestForEligibleCharacters)
{
    Settings settings;
    EXPECT_TRUE(FindsBooks(settings, FemaleOgres, FemaleOgreBarbarian, true));
    EXPECT_FALSE(FindsBooks(settings, FemaleOgres, FemaleOgreBarbarian, false));
    EXPECT_FALSE(FindsBooks(settings, FemaleOgres, MaleOgreBarbarian, true));
    settings.BookDropChance = 0.0f;
    EXPECT_FALSE(FindsBooks(settings, FemaleOgres, FemaleOgreBarbarian, true));
}

TEST(Subclass, TheClassMenuListsOtherAllowedClasses)
{
    EXPECT_TRUE(AllowsAnySpecializationOf(FemaleOgres, FemaleOgreBarbarian, 23));
    EXPECT_FALSE(AllowsAnySpecializationOf(FemaleOgres, FemaleOgreBarbarian, 12));
    std::vector<Pair> const deathOnly = { { 53, GenderMaskFemale, 12, 23, 34 } };
    EXPECT_TRUE(AllowsAnySpecializationOf(deathOnly, FemaleOgreBarbarian, 23));
    EXPECT_FALSE(AllowsAnySpecializationOf(deathOnly, FemaleOgreBarbarian, 24));
}

TEST(Subclass, EachRaceFollowsItsOwnStory)
{
    std::vector<Story> const stories = { { 0, GenderMaskMale | GenderMaskFemale, 1, 2 },
        { 32, GenderMaskMale, 9530020, 9530020 } };
    Settings const settings;
    Settings const twins = WithStory(settings, stories, { 32, 0, 12, 20 });
    EXPECT_EQ(twins.QuestId, 9530020u);
    EXPECT_EQ(twins.BookItemId, 9530020u);
    EXPECT_EQ(WithStory(settings, stories, FemaleOgreBarbarian).QuestId, 1u);
    EXPECT_EQ(WithStory(settings, { stories[1] }, FemaleOgreBarbarian).QuestId, settings.QuestId);
    EXPECT_EQ(WithStory(settings, { stories[1] }, { 32, 1, 12, 20 }).BookItemId, settings.BookItemId);
}

TEST(Subclass, TheTreeCountLimitsTheBorrowedSpecializations)
{
    std::vector<std::uint16_t> const mageSpecs = { 86, 87, 88 };
    std::vector<Tree> const fire = { { 108, 86 } };
    std::vector<Tree> const fireFrost = { { 108, 86 }, { 108, 88 } };
    std::vector<Tree> const all = { { 108, 86 }, { 108, 87 }, { 108, 88 } };
    EXPECT_EQ(BorrowedTrees({ 108, 86, 88 }, false, mageSpecs, 1), fire);
    EXPECT_EQ(BorrowedTrees({ 108, 86, 88 }, false, mageSpecs, 2), fireFrost);
    EXPECT_EQ(BorrowedTrees({ 108, 86 }, false, mageSpecs, 2), fire);
    EXPECT_EQ(BorrowedTrees({ 108, 86 }, false, mageSpecs, 3), all);
    std::vector<std::uint16_t> const necromancerSpecs = { 34, 35, 36 };
    std::vector<Tree> const classAndTwo = { { 23, 0 }, { 23, 34 }, { 23, 36 } };
    EXPECT_EQ(BorrowedTrees({ 23, 34, 36 }, true, necromancerSpecs, 2), classAndTwo);
    EXPECT_EQ(BorrowedTrees({ 23, 34 }, true, necromancerSpecs, 1), (std::vector<Tree>{ { 23, 0 }, { 23, 34 } }));
}

TEST(Subclass, ClassKindsFilterMainsAndSubclasses)
{
    EXPECT_TRUE(KindAllows(ClassKinds::All, true));
    EXPECT_TRUE(KindAllows(ClassKinds::All, false));
    EXPECT_TRUE(KindAllows(ClassKinds::Standard, true));
    EXPECT_FALSE(KindAllows(ClassKinds::Standard, false));
    EXPECT_FALSE(KindAllows(ClassKinds::CoA, true));
    EXPECT_TRUE(KindAllows(ClassKinds::CoA, false));
}

TEST(Subclass, TheCyclopsEchoesTheHelmetUntilSheChoosesHerOwn)
{
    EXPECT_EQ(CyclopsHelmet(false, false, 12640, 0), 12640u);
    EXPECT_EQ(CyclopsHelmet(false, false, 12640, 16955), 12640u);
    EXPECT_EQ(CyclopsHelmet(false, true, 12640, 16955), 0u);
    EXPECT_EQ(CyclopsHelmet(true, false, 12640, 0), 12640u);
    EXPECT_EQ(CyclopsHelmet(true, true, 12640, 0), 0u);
    EXPECT_EQ(CyclopsHelmet(true, true, 12640, 16955), 16955u);
    EXPECT_EQ(CyclopsHelmet(true, false, 12640, BareCyclopsHead), 0u);
}

TEST(Subclass, AStandardMainBorrowsTheCoAClassBudgetForTheLentTrees)
{
    Subclass::Settings settings;
    std::vector<Subclass::Tree> const trees = { { 12, 0 }, { 12, 4001 } };
    std::uint32_t classPoints = 0;
    std::uint32_t specializationPoints = 0;
    Subclass::AddLentClassPoints(settings, true, Subclass::SpecializationTreeCount(trees), 36, 35, classPoints,
        specializationPoints);
    EXPECT_EQ(classPoints, 36u);
    EXPECT_EQ(specializationPoints, 35u);

    settings.BorrowedPointsPercent = 50;
    classPoints = 0;
    specializationPoints = 0;
    Subclass::AddLentClassPoints(settings, false, 2, 36, 35, classPoints, specializationPoints);
    EXPECT_EQ(classPoints, 0u);
    EXPECT_EQ(specializationPoints, 35u);
}

TEST(Subclass, TheOtherHalfHealsWhatIsMissingWithoutOverhealing)
{
    EXPECT_FALSE(HealWorthCasting(500, 0, 100.0f));
    EXPECT_FALSE(HealWorthCasting(100, 1000, 90.0f));
    EXPECT_TRUE(HealWorthCasting(800, 1000, 70.0f));
    EXPECT_FALSE(HealWorthCasting(3000, 1000, 70.0f));
    EXPECT_FALSE(HealWorthCasting(9000, 6000, 40.0f));
    EXPECT_TRUE(HealWorthCasting(9000, 8000, 20.0f));
}

TEST(Subclass, TheMostHurtFriendGetsTheBiggestFittingHeal)
{
    EXPECT_TRUE(BetterHeal(30.0f, 500, 60.0f, 2000));
    EXPECT_FALSE(BetterHeal(60.0f, 2000, 30.0f, 500));
    EXPECT_TRUE(BetterHeal(50.0f, 2000, 50.0f, 500));
}

TEST(Subclass, TheOtherHalfTauntsOnlyWhatATankLostToAFriend)
{
    EXPECT_TRUE(TauntNeeded(true, false, true));
    EXPECT_FALSE(TauntNeeded(true, true, false));
    EXPECT_FALSE(TauntNeeded(false, false, true));
    EXPECT_FALSE(TauntNeeded(true, false, false));
}

TEST(Subclass, BotsTakeTheLeastUsedSubclass)
{
    EXPECT_EQ(LeastUsed({ 3, 1, 2, 1 }), 1u);
    EXPECT_EQ(LeastUsed({ 0, 0 }), 0u);
}

TEST(Subclass, ABotSpreadsItsBorrowedPointsRankByRank)
{
    std::vector<Offer> const offers = {
        { 1, 3, 0, 1, 10, {} },
        { 2, 2, 0, 1, 10, {} },
        { 3, 1, 1, 0, 10, {} },
        { 4, 1, 0, 1, 60, {} },
        { 5, 1, 0, 1, 10, { 9 } },
        { 6, 1, 0, 1, 10, { 3 } }
    };
    std::vector<Rank> const planned = PlanRanks(offers, { { 1, 1 } }, 40, 1, 4);
    EXPECT_EQ(RankIn(planned, 1), 3u);
    EXPECT_EQ(RankIn(planned, 2), 1u);
    EXPECT_EQ(RankIn(planned, 3), 1u);
    EXPECT_EQ(RankIn(planned, 4), 0u);
    EXPECT_EQ(RankIn(planned, 5), 0u);
    EXPECT_EQ(RankIn(planned, 6), 1u);
}

TEST(Subclass, ABorrowedTalentOpensFromAnyLinkedTalent)
{
    std::vector<Offer> offers = {
        { 1, 1, 1, 0, 10, {} },
        { 2, 2, 1, 0, 10, {} },
        { 3, 1, 1, 0, 10, {} },
        { 4, 1, 1, 0, 10, {} },
    };
    offers[2].Links = { 1, 2 };
    offers[3].Links = { 2 };
    offers[3].LinksMustBeMaxed = true;
    EXPECT_EQ(GateOf(offers, {}, offers[2], 20), Gate::Link);
    EXPECT_EQ(GateOf(offers, { { 2, 1 } }, offers[2], 20), Gate::Open);
    EXPECT_EQ(GateOf(offers, { { 2, 1 } }, offers[3], 20), Gate::Link);
    EXPECT_EQ(GateOf(offers, { { 2, 2 } }, offers[3], 20), Gate::Open);
    EXPECT_EQ(GateOf(offers, { { 2, 2 } }, offers[3], 9), Gate::Level);
}

TEST(Subclass, ABorrowedTalentRowOpensWithPointsSpentInLowerRows)
{
    std::vector<Offer> offers = {
        { 1, 5, 1, 0, 10, {} },
        { 2, 5, 1, 0, 10, {} },
        { 3, 1, 1, 0, 10, {} },
        { 4, 1, 0, 1, 10, {} },
    };
    offers[1].ClassInvestment = 5;
    offers[2].ClassInvestment = 9;
    offers[3].SpecId = 7;
    offers[3].SpecInvestment = 1;
    EXPECT_EQ(GateOf(offers, { { 1, 4 } }, offers[1], 20), Gate::Investment);
    EXPECT_EQ(GateOf(offers, { { 1, 5 } }, offers[1], 20), Gate::Open);
    EXPECT_EQ(GateOf(offers, { { 1, 5 }, { 2, 3 } }, offers[2], 20), Gate::Investment);
    EXPECT_EQ(GateOf(offers, { { 1, 5 }, { 2, 4 } }, offers[2], 20), Gate::Open);
    EXPECT_EQ(GateOf(offers, { { 1, 5 } }, offers[3], 20), Gate::Investment);
}

TEST(Subclass, OnlyOneTalentOfAChoiceGroupIsHeld)
{
    std::vector<Offer> offers = {
        { 1, 1, 1, 0, 10, {} },
        { 2, 1, 1, 0, 10, {} },
        { 3, 1, 1, 0, 10, {} },
    };
    offers[0].Group = offers[1].Group = 681436;
    offers[2].Group = SharedGroup;
    EXPECT_EQ(GateOf(offers, { { 1, 1 } }, offers[1], 20), Gate::Group);
    EXPECT_EQ(GateOf(offers, { { 1, 1 } }, offers[0], 20), Gate::Open);
    EXPECT_EQ(GateOf(offers, { { 1, 1 } }, offers[2], 20), Gate::Open);
    EXPECT_EQ(GateOf(offers, {}, { 9, 1, 1, 0, 10, { 5 } }, 20), Gate::Requirement);
}

TEST(Subclass, UnlearningATalentMayNotStrandTheTalentsBuiltOnIt)
{
    std::vector<Offer> offers = {
        { 1, 1, 1, 0, 10, {} },
        { 2, 1, 1, 0, 10, {} },
        { 3, 1, 1, 0, 10, {} },
    };
    offers[1].Links = { 1 };
    offers[2].Links = { 9 };
    std::vector<Rank> const before = { { 1, 1 }, { 2, 1 }, { 3, 1 } };
    EXPECT_EQ(StrandedBy(offers, before, { { 1, 0 }, { 2, 1 }, { 3, 1 } }, 20), 2u);
    EXPECT_EQ(StrandedBy(offers, before, { { 1, 1 }, { 2, 0 }, { 3, 1 } }, 20), 0u);
}

TEST(Subclass, ABotOnlySpendsWhereTheTreeIsOpen)
{
    std::vector<Offer> offers = {
        { 1, 1, 1, 0, 10, {} },
        { 2, 1, 1, 0, 10, {} },
        { 3, 1, 1, 0, 10, {} },
    };
    offers[0].Links = { 2 };
    offers[2].Links = { 9 };
    std::vector<Rank> const planned = PlanRanks(offers, {}, 40, 5, 0);
    EXPECT_EQ(RankIn(planned, 1), 1u);
    EXPECT_EQ(RankIn(planned, 2), 1u);
    EXPECT_EQ(RankIn(planned, 3), 0u);
}

TEST(Subclass, TheTwinsSplitOnePoolIntoTwoHalves)
{
    EXPECT_FLOAT_EQ(SplitShare(-1.0f, 0, 1000, 500.0f, false), 500.0f);
    EXPECT_FLOAT_EQ(SplitShare(500.0f, 1000, 800, 500.0f, true), 300.0f);
    EXPECT_FLOAT_EQ(SplitShare(300.0f, 800, 600, 500.0f, false), 300.0f);
    EXPECT_FLOAT_EQ(SplitShare(300.0f, 600, 700, 500.0f, false), 350.0f);
    EXPECT_FLOAT_EQ(SplitShare(350.0f, 700, 100, 500.0f, false), 100.0f);
    EXPECT_FLOAT_EQ(SplitShare(100.0f, 100, 0, 500.0f, true), 0.0f);
    EXPECT_FLOAT_EQ(SplitShare(450.0f, 900, 1000, 500.0f, false), 500.0f);
}

TEST(Subclass, ABorrowedRankCostsPointsFromItsOwnPool)
{
    Offer const classNode = { 1, 2, 1, 0, 10, {}, 0 };
    Offer const specNode = { 2, 3, 0, 1, 10, {}, 99 };
    EXPECT_TRUE(Affords(classNode, 0, 1, 1, 0));
    EXPECT_FALSE(Affords(classNode, 0, 1, 0, 5));
    EXPECT_FALSE(Affords(classNode, 0, 2, 1, 0));
    EXPECT_TRUE(Affords(specNode, 1, 3, 0, 2));
    EXPECT_FALSE(Affords(specNode, 0, 1, 5, 0));
    EXPECT_TRUE(Affords(specNode, 2, 1, 0, 0));
}

TEST(Subclass, ARiderKeepsTheWeaponsHeHoldsWhenHandedBlankSlots)
{
    HeldWeapons held;
    HoldShownWeapons(held, { { 5200, 0, 125796 }, { 7, 0, 0 } });
    HoldShownWeapons(held, { { 0, 0, 125796 }, { 0, 0, 0 } });
    EXPECT_EQ(held.Entries[0], 5200u);
    EXPECT_EQ(held.Enchants[0], 7u);
    EXPECT_EQ(held.Entries[2], 125796u);
    HoldShownWeapons(held, { { 3441, 0, 0 }, { 0, 0, 0 } });
    EXPECT_EQ(held.Entries[0], 3441u);
    EXPECT_EQ(held.Enchants[0], 0u);
}

TEST(Subclass, TheAddonLearnsTheRaceByIdNotByItsName)
{
    EXPECT_STREQ(RaceToken(TwoHeadedOgreRace), "ogre");
    EXPECT_STREQ(RaceToken(ThinHumanRace), "twins");
    EXPECT_STREQ(RaceToken(32), "-");
    EXPECT_STREQ(RaceToken(53), "-");
}

TEST(Subclass, AHeroRaceNeedsTheSecurityAndAHighEnoughCharacter)
{
    Settings settings;
    EXPECT_EQ(HeroRaceRefusalFor(settings, 0, 59), HeroRaceRefusal::Level);
    EXPECT_EQ(HeroRaceRefusalFor(settings, 0, 60), HeroRaceRefusal::None);
    EXPECT_EQ(HeroRaceRefusalFor(settings, 1, 0), HeroRaceRefusal::None);
    settings.HeroRaceLevel = 0;
    EXPECT_EQ(HeroRaceRefusalFor(settings, 0, 0), HeroRaceRefusal::None);
    settings.HeroRaceSecurity = 2;
    EXPECT_EQ(HeroRaceRefusalFor(settings, 1, 80), HeroRaceRefusal::Security);
    EXPECT_EQ(HeroRaceRefusalFor(settings, 2, 0), HeroRaceRefusal::None);
}

TEST(Subclass, OnlySpecializationsWithoutACloseRoleAndWithADistantOneKeepTheirDistance)
{
    EXPECT_TRUE(KeepsDistance({ false, false, true, false, false }));
    EXPECT_TRUE(KeepsDistance({ false, false, false, false, true }));
    EXPECT_TRUE(KeepsDistance({ true, false, true, false, false }));
    EXPECT_FALSE(KeepsDistance({ true, false, false, false, false }));
    EXPECT_FALSE(KeepsDistance({ false, false, false, false, false }));
    EXPECT_FALSE(KeepsDistance({ true, true, true, true, true }));
    EXPECT_FALSE(KeepsDistance({ true, false, false, true, false }));
}

TEST(Subclass, ATimedHalfFormEndsWhenItsTimeRunsOutAndAnUntimedOneNever)
{
    EXPECT_FALSE(HalfFormExpired(0, 500000));
    EXPECT_FALSE(HalfFormExpired(30000, 29999));
    EXPECT_TRUE(HalfFormExpired(30000, 30000));
    EXPECT_TRUE(HalfFormExpired(30000, 45000));
}

TEST(Subclass, UnderAHatTheTwinsWearACutOfTheirOwnHairstyleWithTheirBeard)
{
    EXPECT_EQ(FacialUnderHat(3, 1, false), 3);
    EXPECT_EQ(FacialUnderHat(3, 0, true), 3 + ThinTwinsBeards);
    EXPECT_EQ(FacialUnderHat(3, 1, true), 3 + 2 * ThinTwinsBeards);
    EXPECT_EQ(FacialUnderHat(3, 2, true), 3 + 3 * ThinTwinsBeards);
    EXPECT_EQ(FacialUnderHat(3, 3, true), 3);
    EXPECT_EQ(FacialUnderHat(3 + 2 * ThinTwinsBeards, 2, false), 3);
    EXPECT_EQ(FacialUnderHat(6 + ThinTwinsBeards, 2, true), 6 + 3 * ThinTwinsBeards);
}

TEST(Subclass, AKulTiranTwinKeepsTheTwinsSkinHairAndBeardGeosets)
{
    using Features = std::array<std::uint8_t, 5>;
    EXPECT_EQ(KulTiranFeatures(Features{ 2, 0, 0, 3, 0 }), (Features{ 2, 0, 1, 3, 4 }));
    EXPECT_EQ(KulTiranFeatures(Features{ 3, 0, 3, 1, 4 }), (Features{ 3, 0, 4, 1, 20 }));
    EXPECT_EQ(KulTiranFeatures(Features{ 1, 0, 2, 0, 6 + 2 * ThinTwinsBeards }), (Features{ 1, 0, 3, 0, 20 }));
    EXPECT_EQ(KulTiranFeatures(Features{ 9, 4, 9, 20, 3 }), (Features{ 5, 0, 5, 12, 16 }));
}

TEST(Subclass, TheThinTwinsBrotherWearsTheMirroredModelWhenOneIsSet)
{
    EXPECT_EQ(BrotherDisplay(ThinTwinsDisplay, 977602), 977602u);
    EXPECT_EQ(BrotherDisplay(ThinTwinsDisplay, 0), ThinTwinsDisplay);
    EXPECT_EQ(BrotherDisplay(977600, 977602), 977600u);
}

TEST(Subclass, TheThinTwinsBrotherKeepsThePlayersFeatureUntilHisOwnIsChosen)
{
    EXPECT_EQ(BrotherFeature(2, SameAsPlayer), 2);
    EXPECT_EQ(BrotherFeature(2, 0), 0);
    EXPECT_EQ(BrotherFeature(0, 5), 5);
}

TEST(Subclass, TheThinTwinsBrotherOnlyTakesFeaturesTheRaceOffers)
{
    EXPECT_TRUE(BrotherFeatureFits(SameAsPlayer, 4));
    EXPECT_TRUE(BrotherFeatureFits(3, 4));
    EXPECT_FALSE(BrotherFeatureFits(4, 4));
    EXPECT_FALSE(BrotherFeatureFits(0, 0));
}

namespace
{
SpecializationRoles const MeleeRoles = { true, false, false, false, false };
SpecializationRoles const TankRoles = { false, false, false, true, false };
SpecializationRoles const CasterRoles = { false, false, true, false, false };
SpecializationRoles const RangedRoles = { false, true, false, false, false };
SpecializationRoles const HealerRoles = { false, false, false, false, true };
PairHead const MeleeHead = { true, false, 20, MeleeRoles };
PairHead const CasterHead = { true, false, 20, CasterRoles };
}

TEST(Subclass, TheMaleOgreAndTheFemaleSlotOfTheTwinsAreTwoPlayersBodies)
{
    EXPECT_TRUE(IsTwoPlayersBody(TwoHeadedOgreRace, 0));
    EXPECT_FALSE(IsTwoPlayersBody(TwoHeadedOgreRace, 1));
    EXPECT_FALSE(IsTwoPlayersBody(ThinHumanRace, 0));
    EXPECT_TRUE(IsTwoPlayersBody(ThinHumanRace, 1));
}

TEST(Subclass, TheLeftHeadFightsUpCloseAndTheRightHeadFromAfar)
{
    EXPECT_TRUE(FitsLeftHead(MeleeRoles));
    EXPECT_TRUE(FitsLeftHead(TankRoles));
    EXPECT_FALSE(FitsLeftHead(CasterRoles));
    EXPECT_FALSE(FitsLeftHead(HealerRoles));
    EXPECT_TRUE(FitsRightHead(CasterRoles));
    EXPECT_TRUE(FitsRightHead(RangedRoles));
    EXPECT_FALSE(FitsRightHead(MeleeRoles));
    EXPECT_TRUE(FitsRightHead(HealerRoles));
}

TEST(Subclass, AMeleeLeftHeadAndACasterRightHeadPairUp)
{
    EXPECT_EQ(CheckPair(MeleeHead, CasterHead), PairRefusal::None);
    EXPECT_EQ(CheckPair({ true, false, 20, TankRoles }, { true, false, 20, RangedRoles }), PairRefusal::None);
}

TEST(Subclass, BothHeadsMustBeFreeTwoPlayersBodies)
{
    EXPECT_EQ(CheckPair({ false, false, 20, MeleeRoles }, CasterHead), PairRefusal::LeftNotTwoPlayers);
    EXPECT_EQ(CheckPair(MeleeHead, { false, false, 20, CasterRoles }), PairRefusal::RightNotTwoPlayers);
    EXPECT_EQ(CheckPair({ true, true, 20, MeleeRoles }, CasterHead), PairRefusal::LeftPaired);
    EXPECT_EQ(CheckPair(MeleeHead, { true, true, 20, CasterRoles }), PairRefusal::RightPaired);
}

TEST(Subclass, TwoBotsNeverPairUp)
{
    PairHead botMelee = MeleeHead;
    PairHead botCaster = CasterHead;
    botMelee.Bot = true;
    botCaster.Bot = true;
    EXPECT_EQ(CheckPair(botMelee, botCaster), PairRefusal::BothBots);
    EXPECT_EQ(CheckPair(MeleeHead, botCaster), PairRefusal::None);
    EXPECT_EQ(CheckPair(botMelee, CasterHead), PairRefusal::None);
}

TEST(Subclass, HeadsPairOnlyWithinThreeLevels)
{
    EXPECT_EQ(CheckPair({ true, false, 23, MeleeRoles }, CasterHead), PairRefusal::None);
    EXPECT_EQ(CheckPair(MeleeHead, { true, false, 17, CasterRoles }), PairRefusal::None);
    EXPECT_EQ(CheckPair({ true, false, 24, MeleeRoles }, CasterHead), PairRefusal::LevelGap);
    EXPECT_EQ(CheckPair(MeleeHead, { true, false, 16, CasterRoles }), PairRefusal::LevelGap);
}

TEST(Subclass, EachHeadNeedsASpecializationThatFitsIt)
{
    EXPECT_EQ(CheckPair(CasterHead, CasterHead), PairRefusal::LeftSpecialization);
    EXPECT_EQ(CheckPair(MeleeHead, MeleeHead), PairRefusal::RightSpecialization);
    EXPECT_EQ(CheckPair(MeleeHead, { true, false, 20, HealerRoles }), PairRefusal::None);
    EXPECT_EQ(CheckPair({ true, false, 20, HealerRoles }, CasterHead), PairRefusal::LeftSpecialization);
}

TEST(Subclass, TheEchoKeepsEveryWornSlotWithStatsButNotShirtOrTabard)
{
    std::vector<std::uint8_t> echoed;
    for (std::uint8_t slot = 0; slot < 40; ++slot)
        if (IsEchoSlot(slot))
            echoed.push_back(slot);
    EXPECT_EQ(echoed, (std::vector<std::uint8_t>{ 0, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 }));
}

TEST(Subclass, MovementGoesToTheBodyAndRangedWeaponAttacksToTheRangedHead)
{
    SpellShape blink;
    blink.Effects = { 5, 0, 0 };
    blink.TargetsA = { 1, 0, 0 };
    EXPECT_EQ(BorrowOf(blink), Borrow::Movement);
    SpellShape charge;
    charge.Effects = { 96, 0, 0 };
    EXPECT_EQ(BorrowOf(charge), Borrow::Movement);
    SpellShape sprint;
    sprint.Effects = { 6, 0, 0 };
    sprint.Auras = { 31, 0, 0 };
    sprint.TargetsA = { 1, 0, 0 };
    EXPECT_EQ(BorrowOf(sprint), Borrow::Movement);
    SpellShape throwWeapon;
    throwWeapon.EquippedClass = 2;
    throwWeapon.EquippedSubClassMask = 1u << 16;
    EXPECT_EQ(BorrowOf(throwWeapon), Borrow::Ranged);
}

TEST(Subclass, MeleeAbilitiesAndMeleeBuffsGoToTheMeleeHead)
{
    SpellShape wildclaw;
    wildclaw.Effects = { 2, 0, 0 };
    wildclaw.DamageClass = 2;
    wildclaw.MaxRange = 5.0f;
    EXPECT_EQ(BorrowOf(wildclaw), Borrow::Melee);
    SpellShape needsAnAxe;
    needsAnAxe.EquippedClass = 2;
    needsAnAxe.EquippedSubClassMask = (1u << 0) | (1u << 1);
    EXPECT_EQ(BorrowOf(needsAnAxe), Borrow::Melee);
    SpellShape battleShout;
    battleShout.Effects = { 6, 0, 0 };
    battleShout.Auras = { 99, 0, 0 };
    battleShout.TargetsA = { 20, 0, 0 };
    battleShout.Duration = 120000;
    battleShout.Positive = true;
    EXPECT_EQ(BorrowOf(battleShout), Borrow::Melee);
    SpellShape strength;
    strength.Effects = { 6, 0, 0 };
    strength.Auras = { 29, 0, 0 };
    strength.AuraValues = { 0, 0, 0 };
    strength.Duration = 1800000;
    strength.Positive = true;
    EXPECT_EQ(BorrowOf(strength), Borrow::Melee);
    SpellShape taunt;
    taunt.Effects = { 114, 6, 0 };
    taunt.Auras = { 0, 11, 0 };
    taunt.MaxRange = 30.0f;
    EXPECT_EQ(BorrowOf(taunt), Borrow::Melee);
}

TEST(Subclass, RangedCastChanneledAndLongNonMeleeBuffsGoToTheRangedHead)
{
    SpellShape bolt;
    bolt.Effects = { 2, 0, 0 };
    bolt.DamageClass = 1;
    bolt.MaxRange = 30.0f;
    bolt.CastTime = 2500;
    EXPECT_EQ(BorrowOf(bolt), Borrow::Ranged);
    SpellShape selfHealWithCast;
    selfHealWithCast.Effects = { 10, 0, 0 };
    selfHealWithCast.CastTime = 1500;
    EXPECT_EQ(BorrowOf(selfHealWithCast), Borrow::Ranged);
    SpellShape channel;
    channel.Effects = { 6, 0, 0 };
    channel.Auras = { 3, 0, 0 };
    channel.Channeled = true;
    EXPECT_EQ(BorrowOf(channel), Borrow::Ranged);
    SpellShape intellect;
    intellect.Effects = { 6, 0, 0 };
    intellect.Auras = { 29, 0, 0 };
    intellect.AuraValues = { 3, 0, 0 };
    intellect.Duration = 1800000;
    intellect.Positive = true;
    EXPECT_EQ(BorrowOf(intellect), Borrow::Ranged);
    SpellShape aura;
    aura.Effects = { 35, 0, 0 };
    aura.Auras = { 22, 0, 0 };
    aura.Duration = -1;
    aura.Positive = true;
    EXPECT_EQ(BorrowOf(aura), Borrow::Ranged);
}

TEST(Subclass, StancesFormsAndShortInstantSelfSpellsStayWithTheirOwner)
{
    SpellShape stance;
    stance.Effects = { 6, 0, 0 };
    stance.Auras = { 36, 0, 0 };
    stance.Duration = -1;
    stance.Positive = true;
    EXPECT_EQ(BorrowOf(stance), Borrow::None);
    SpellShape enrage;
    enrage.Effects = { 6, 0, 0 };
    enrage.Auras = { 79, 0, 0 };
    enrage.Duration = 12000;
    enrage.Positive = true;
    EXPECT_EQ(BorrowOf(enrage), Borrow::None);
    SpellShape mount;
    mount.Effects = { 6, 3, 3 };
    mount.Auras = { 78, 0, 0 };
    mount.CastTime = 1500;
    mount.Duration = -1;
    mount.Positive = true;
    EXPECT_EQ(BorrowOf(mount), Borrow::None);
}

TEST(Subclass, FearsTeleportsOfOthersPassivesAndMeleeWeaponsAreNotBorrowed)
{
    SpellShape fear;
    fear.Effects = { 6, 6, 0 };
    fear.Auras = { 7, 31, 0 };
    fear.TargetsA = { 6, 1, 0 };
    EXPECT_EQ(BorrowOf(fear), Borrow::None);
    SpellShape summon;
    summon.Effects = { 5, 0, 0 };
    summon.TargetsA = { 6, 0, 0 };
    EXPECT_EQ(BorrowOf(summon), Borrow::None);
    SpellShape fleetFooted;
    fleetFooted.Passive = true;
    fleetFooted.Auras = { 31, 0, 0 };
    fleetFooted.TargetsA = { 1, 0, 0 };
    EXPECT_EQ(BorrowOf(fleetFooted), Borrow::None);
    SpellShape anyWeapon;
    anyWeapon.EquippedClass = 2;
    anyWeapon.EquippedSubClassMask = (1u << 16) | (1u << 7);
    EXPECT_EQ(BorrowOf(anyWeapon), Borrow::None);
}

TEST(Subclass, TheBodyCastsBorrowedSpellsAndThePresserPaysItsOwnShare)
{
    EXPECT_TRUE(BodyCasts(Borrow::Movement, true));
    EXPECT_TRUE(BodyCasts(Borrow::Ranged, false));
    EXPECT_TRUE(BodyCasts(Borrow::Melee, true));
    EXPECT_FALSE(BodyCasts(Borrow::Melee, false));
    EXPECT_FALSE(BodyCasts(Borrow::Ranged, true));
    EXPECT_FALSE(BodyCasts(Borrow::Movement, false));
    EXPECT_FALSE(BodyCasts(Borrow::None, true));
    EXPECT_EQ(ShareOfOwnPower(210, 2100, 1000), 100u);
    EXPECT_EQ(ShareOfOwnPower(45, 100, 1000), 450u);
    EXPECT_EQ(ShareOfOwnPower(1, 3000, 100), 1u);
    EXPECT_EQ(ShareOfOwnPower(0, 100, 100), 0u);
}

TEST(Subclass, BeforeASpecializationIsChosenTheClassRolesDecideTheHead)
{
    EXPECT_FALSE(HasAnyRole(SpecializationRoles{}));
    SpecializationRoles const both = Joined(MeleeRoles, CasterRoles);
    EXPECT_TRUE(HasAnyRole(both));
    EXPECT_TRUE(FitsLeftHead(both));
    EXPECT_TRUE(FitsRightHead(both));
    EXPECT_EQ(CheckPair({ true, false, 1, MeleeRoles }, { true, false, 1, Joined(CasterRoles, HealerRoles) }),
        PairRefusal::None);
}

TEST(Subclass, AJoinedBodyNameSplitsIntoTheMeleeAndRangedHeads)
{
    auto const heads = SplitJoinedName("Grogh'Rogh");
    ASSERT_TRUE(heads.has_value());
    EXPECT_EQ(heads->first, "Grogh");
    EXPECT_EQ(heads->second, "Rogh");
    EXPECT_FALSE(SplitJoinedName("Grogh").has_value());
    EXPECT_FALSE(SplitJoinedName("'Rogh").has_value());
    EXPECT_FALSE(SplitJoinedName("Grogh'").has_value());
    EXPECT_FALSE(SplitJoinedName("Gro'gh'Rogh").has_value());
    auto const brothers = SplitJoinedName("Warken&Flarken");
    ASSERT_TRUE(brothers.has_value());
    EXPECT_EQ(brothers->first, "Warken");
    EXPECT_EQ(brothers->second, "Flarken");
    EXPECT_FALSE(SplitJoinedName("&Flarken").has_value());
    EXPECT_FALSE(SplitJoinedName("Warken'Flar&ken").has_value());
}

TEST(Subclass, TheOgreJoinsHerHeadsWithAnApostropheAndTheTwinsWithAnAmpersand)
{
    EXPECT_EQ(JoinedName(TwoHeadedOgreRace, "Grogh", "Rogh"), "Grogh'Rogh");
    EXPECT_EQ(JoinedName(ThinHumanRace, "Warken", "Flarken"), "Warken & Flarken");
    EXPECT_EQ(HeadTitle(TwoHeadedOgreRace, false), "Ranged Head");
    EXPECT_EQ(HeadTitle(ThinHumanRace, false), "other brother (ranged)");
    EXPECT_EQ(HeadTitle(ThinHumanRace, true), "other brother (melee)");
    EXPECT_EQ(WhisperName(TwoHeadedOgreRace, "Grogh", "Rogh"), "Grogh'Rogh");
    EXPECT_EQ(WhisperName(ThinHumanRace, "Warken", "Flarken"), "Warken&Flarken");
}

TEST(Subclass, TheHeadChosenAtCreationRidesOnTheNameAndDecidesWhoSendsThePairRequest)
{
    auto const melee = SplitCreationHead("Warken#M");
    ASSERT_TRUE(melee.has_value());
    EXPECT_EQ(melee->first, "Warken");
    EXPECT_EQ(melee->second, ChosenHead::Left);
    auto const ranged = SplitCreationHead("Flarken Second#R");
    ASSERT_TRUE(ranged.has_value());
    EXPECT_EQ(ranged->first, "Flarken Second");
    EXPECT_EQ(ranged->second, ChosenHead::Right);
    EXPECT_FALSE(SplitCreationHead("Warken").has_value());
    EXPECT_FALSE(SplitCreationHead("#M").has_value());
    EXPECT_FALSE(SplitCreationHead("War#ken#M").has_value());
    EXPECT_FALSE(SplitCreationHead("Warken#X").has_value());

    PairHead hybrid{ true, false, 1, SpecializationRoles{ true, false, true, false, false } };
    PairHead chosenMelee = hybrid;
    chosenMelee.Chosen = ChosenHead::Left;
    PairHead chosenRanged = hybrid;
    chosenRanged.Chosen = ChosenHead::Right;
    EXPECT_EQ(CheckPair(chosenMelee, chosenRanged), PairRefusal::None);
    EXPECT_EQ(CheckPair(chosenRanged, chosenMelee), PairRefusal::LeftChoseRanged);
    EXPECT_EQ(CheckPair(hybrid, chosenMelee), PairRefusal::RightChoseMelee);
    EXPECT_EQ(CheckPair(hybrid, hybrid), PairRefusal::None);
}

TEST(Subclass, AWhisperToTheFirstBrotherDropsTheSecondBrothersName)
{
    EXPECT_EQ(WithoutRiderName("& Flarken hi there", "Flarken"), "hi there");
    EXPECT_EQ(WithoutRiderName("& flarken  hi", "Flarken"), "hi");
    EXPECT_EQ(WithoutRiderName("& Flarken", "Flarken"), "");
    EXPECT_FALSE(WithoutRiderName("& Flarkenson hi", "Flarken").has_value());
    EXPECT_FALSE(WithoutRiderName("hi & Flarken", "Flarken").has_value());
    EXPECT_FALSE(WithoutRiderName("& Warken hi", "Flarken").has_value());
}

TEST(Subclass, BothHeadsOnOneFoeAgreeAndStackUpToTheLimit)
{
    AccordSettings const settings;
    Accord accord;
    accord = AccordAfterHit(accord, true, 7, 1000, settings);
    EXPECT_EQ(accord.Mode, AccordMode::None);
    accord = AccordAfterHit(accord, false, 7, 1500, settings);
    EXPECT_EQ(accord.Mode, AccordMode::Agree);
    EXPECT_EQ(accord.Stacks, 1u);
    accord = AccordAfterHit(accord, true, 7, 2000, settings);
    EXPECT_EQ(accord.Stacks, 1u);
    accord = AccordAfterHit(accord, false, 7, 2500, settings);
    accord = AccordAfterHit(accord, true, 7, 3000, settings);
    accord = AccordAfterHit(accord, false, 7, 3500, settings);
    accord = AccordAfterHit(accord, true, 7, 4000, settings);
    accord = AccordAfterHit(accord, false, 7, 4500, settings);
    EXPECT_EQ(accord.Stacks, 3u);
}

TEST(Subclass, HeadsOnDifferentFoesDisagreeAndASwitchStartsAtOneStack)
{
    AccordSettings const settings;
    Accord accord;
    accord = AccordAfterHit(accord, true, 7, 1000, settings);
    accord = AccordAfterHit(accord, false, 7, 1100, settings);
    accord = AccordAfterHit(accord, true, 7, 1200, settings);
    accord = AccordAfterHit(accord, false, 7, 1300, settings);
    EXPECT_EQ(accord.Stacks, 2u);
    accord = AccordAfterHit(accord, true, 8, 1400, settings);
    accord = AccordAfterHit(accord, false, 7, 1500, settings);
    EXPECT_EQ(accord.Mode, AccordMode::Disagree);
    EXPECT_EQ(accord.Stacks, 1u);
}

TEST(Subclass, AnAccordFadesAfterFiveSecondsWithoutSharedHits)
{
    AccordSettings const settings;
    Accord accord;
    accord = AccordAfterHit(accord, true, 7, 1000, settings);
    accord = AccordAfterHit(accord, false, 7, 1100, settings);
    EXPECT_FALSE(AccordExpired(accord, 6100, settings));
    EXPECT_TRUE(AccordExpired(accord, 6101, settings));
    accord = AccordAfterHit(accord, true, 7, 7000, settings);
    EXPECT_EQ(accord.Mode, AccordMode::None);
    EXPECT_EQ(accord.Stacks, 0u);
}

TEST(Subclass, QuestGoldIsSplitWithTheOddCopperToTheMeleeHead)
{
    EXPECT_EQ(QuestGoldShare(101, true), 51);
    EXPECT_EQ(QuestGoldShare(101, false), 50);
    EXPECT_EQ(QuestGoldShare(0, true), 0);
    EXPECT_EQ(QuestGoldShare(-50, false), -50);
}

TEST(Subclass, AHeadIsToppedUpToThePartnersQuestItemsUpToTheRequiredCount)
{
    EXPECT_EQ(QuestItemTopUp(0, 3, 5), 3u);
    EXPECT_EQ(QuestItemTopUp(2, 8, 5), 3u);
    EXPECT_EQ(QuestItemTopUp(4, 2, 5), 0u);
    EXPECT_EQ(QuestItemTopUp(6, 9, 5), 0u);
}

TEST(Subclass, AHeadsQuestCounterCatchesUpWithoutPassingTheRequiredCount)
{
    EXPECT_EQ(QuestCounterCatchUp(1, 4, 8), 4);
    EXPECT_EQ(QuestCounterCatchUp(5, 2, 8), 5);
    EXPECT_EQ(QuestCounterCatchUp(0, 12, 8), 8);
}

TEST(Subclass, ASharedPoolSpreadsWhatBothHeadsHoldOverBothMaxima)
{
    EXPECT_EQ(SharedPool(100, 100, 0, 100), (std::pair<std::uint32_t, std::uint32_t>(50, 50)));
    EXPECT_EQ(SharedPool(30, 100, 60, 200), (std::pair<std::uint32_t, std::uint32_t>(30, 60)));
    EXPECT_EQ(SharedPool(0, 0, 0, 0), (std::pair<std::uint32_t, std::uint32_t>(0, 0)));
}

TEST(Subclass, TheRangedHeadNeedsNoGearButMayNeedEverythingElse)
{
    EXPECT_FALSE(RangedHeadMayNeed(2));
    EXPECT_FALSE(RangedHeadMayNeed(4));
    EXPECT_TRUE(RangedHeadMayNeed(0));
    EXPECT_TRUE(RangedHeadMayNeed(9));
    EXPECT_TRUE(RangedHeadMayNeed(12));
}

TEST(Subclass, TheTwinsCarryTheSecondBrotherOnTheirOwnVisibleSeat)
{
    EXPECT_EQ(BodyVehicleFor(TwoHeadedOgreRace), TwoPlayersVehicle);
    EXPECT_EQ(BodyVehicleFor(ThinHumanRace), TwoPlayersVehicle);
}

TEST(Subclass, BothTwoPlayersBodiesCarryTheMountsPassengers)
{
    EXPECT_EQ(TwoPlayersVehicleCarrying(DriveKartVehicle), TwoPlayersOnDriveKartVehicle);
    EXPECT_EQ(TwoPlayersVehicleCarrying(HordeTravelersMammothVehicle), TwoPlayersOnHordeMammothVehicle);
    EXPECT_EQ(TwoPlayersVehicleCarrying(AllianceTravelersMammothVehicle), TwoPlayersOnAllianceMammothVehicle);
    EXPECT_EQ(TwoPlayersVehicleCarrying(0), 0u);
    EXPECT_TRUE(IsBodyVehicle(TwoPlayersOnDriveKartVehicle, TwoHeadedOgreRace));
    EXPECT_TRUE(IsBodyVehicle(TwoPlayersVehicle, TwoHeadedOgreRace));
    EXPECT_TRUE(IsBodyVehicle(TwoPlayersOnDriveKartVehicle, ThinHumanRace));
    EXPECT_EQ(TwinsCarryVehicleFor(9530), 9630u);
    EXPECT_TRUE(IsBodyVehicle(TwinsCarryVehicleFor(9598), ThinHumanRace));
    EXPECT_FALSE(IsBodyVehicle(TwinsCarryVehicleFor(9530), TwoHeadedOgreRace));
    EXPECT_FALSE(IsTwinsCarryVehicle(9600));
    EXPECT_TRUE(IsFormSeatVehicle(9710));
    EXPECT_FALSE(IsFormSeatVehicle(9532));
    EXPECT_TRUE(IsBodyVehicle(TwinsCarryVehicleFor(9718), ThinHumanRace));
    EXPECT_FALSE(IsTwinsCarryVehicle(9710));
    EXPECT_FALSE(IsTwinsCarryVehicle(50));
    EXPECT_FALSE(IsBodyVehicle(DriveKartVehicle, TwoHeadedOgreRace));
}

TEST(Subclass, OnlyCoAClassesPairUpAsHeads)
{
    SpecializationRoles melee;
    melee.Melee = true;
    SpecializationRoles caster;
    caster.Caster = true;
    PairHead const left{ true, false, 10, melee, true };
    PairHead const right{ true, false, 10, caster, true };
    EXPECT_EQ(CheckPair(left, right), PairRefusal::None);
    EXPECT_EQ(CheckPair(PairHead{ true, false, 10, melee, false }, right), PairRefusal::LeftClass);
    EXPECT_EQ(CheckPair(left, PairHead{ true, false, 10, caster, false }), PairRefusal::RightClass);
}
